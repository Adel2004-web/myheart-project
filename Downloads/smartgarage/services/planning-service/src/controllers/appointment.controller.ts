import { Request, Response, NextFunction } from 'express';
import { prisma } from '../index';
import { publishEvent } from '../config/rabbitmq';

export const getAppointments = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { customerId, vehicleId, status, from, to, page = '1', limit = '20' } = req.query;
    const skip = (parseInt(page as string) - 1) * parseInt(limit as string);

    const where: any = {
      ...(customerId && { customerId }),
      ...(vehicleId && { vehicleId }),
      ...(status && { status }),
      ...(from || to) && {
        scheduledAt: {
          ...(from && { gte: new Date(from as string) }),
          ...(to && { lte: new Date(to as string) }),
        },
      },
    };

    const [appointments, total] = await Promise.all([
      prisma.appointment.findMany({
        where,
        skip,
        take: parseInt(limit as string),
        orderBy: { scheduledAt: 'asc' },
        include: { tasks: true },
      }),
      prisma.appointment.count({ where }),
    ]);

    res.json({
      data: appointments,
      meta: { total, page: parseInt(page as string), limit: parseInt(limit as string) },
    });
  } catch (error) { next(error); }
};

export const getAppointmentById = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const appointment = await prisma.appointment.findUnique({
      where: { id: req.params.id },
      include: { tasks: true },
    });
    if (!appointment) return res.status(404).json({ message: 'Appointment not found' });
    res.json(appointment);
  } catch (error) { next(error); }
};

export const createAppointment = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { customerId, vehicleId, title, description, scheduledAt, estimatedDuration, mechanicId, tasks } = req.body;

    const conflict = await prisma.appointment.findFirst({
      where: {
        mechanicId,
        status: { in: ['SCHEDULED', 'IN_PROGRESS'] },
        scheduledAt: {
          gte: new Date(new Date(scheduledAt).getTime() - estimatedDuration * 60000),
          lte: new Date(new Date(scheduledAt).getTime() + estimatedDuration * 60000),
        },
      },
    });
    if (conflict && mechanicId) {
      return res.status(409).json({ message: 'Mechanic already booked at this time' });
    }

    const appointment = await prisma.appointment.create({
      data: {
        customerId, vehicleId, title, description,
        scheduledAt: new Date(scheduledAt),
        estimatedDuration: estimatedDuration || 60,
        mechanicId,
        tasks: tasks ? { create: tasks } : undefined,
      },
      include: { tasks: true },
    });

    await publishEvent('appointment.created', {
      appointmentId: appointment.id,
      customerId,
      vehicleId,
      scheduledAt,
    });

    res.status(201).json(appointment);
  } catch (error) { next(error); }
};

export const updateAppointmentStatus = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { status } = req.body;
    const existing = await prisma.appointment.findUnique({ where: { id: req.params.id } });
    if (!existing) return res.status(404).json({ message: 'Appointment not found' });

    const data: any = { status };
    if (status === 'IN_PROGRESS') data.startedAt = new Date();
    if (status === 'COMPLETED') data.completedAt = new Date();

    const appointment = await prisma.appointment.update({
      where: { id: req.params.id },
      data,
      include: { tasks: true },
    });

    await publishEvent(`appointment.${status.toLowerCase()}`, {
      appointmentId: appointment.id,
      customerId: appointment.customerId,
      vehicleId: appointment.vehicleId,
    });

    res.json(appointment);
  } catch (error) { next(error); }
};

export const updateAppointment = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.appointment.findUnique({ where: { id: req.params.id } });
    if (!existing) return res.status(404).json({ message: 'Appointment not found' });

    const appointment = await prisma.appointment.update({
      where: { id: req.params.id },
      data: {
        ...req.body,
        scheduledAt: req.body.scheduledAt ? new Date(req.body.scheduledAt) : undefined,
      },
      include: { tasks: true },
    });

    res.json(appointment);
  } catch (error) { next(error); }
};

export const deleteAppointment = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.appointment.findUnique({ where: { id: req.params.id } });
    if (!existing) return res.status(404).json({ message: 'Appointment not found' });

    await prisma.appointment.update({
      where: { id: req.params.id },
      data: { status: 'CANCELLED' },
    });

    await publishEvent('appointment.cancelled', {
      appointmentId: req.params.id,
      customerId: existing.customerId,
    });

    res.status(204).send();
  } catch (error) { next(error); }
};

export const updateTask = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const task = await prisma.task.findUnique({ where: { id: req.params.taskId } });
    if (!task) return res.status(404).json({ message: 'Task not found' });

    const updated = await prisma.task.update({
      where: { id: req.params.taskId },
      data: req.body,
    });
    res.json(updated);
  } catch (error) { next(error); }
};
