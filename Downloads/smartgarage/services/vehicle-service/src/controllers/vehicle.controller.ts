import { Request, Response, NextFunction } from 'express';
import { prisma } from '../index';
import { publishEvent } from '../config/rabbitmq';

export const getVehicles = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { customerId, search, page = '1', limit = '20' } = req.query;
    const skip = (parseInt(page as string) - 1) * parseInt(limit as string);

    const where: any = {
      deletedAt: null,
      ...(customerId && { customerId: customerId as string }),
      ...(search && {
        OR: [
          { brand: { contains: search as string } },
          { model: { contains: search as string } },
          { licensePlate: { contains: search as string } },
          { vin: { contains: search as string } },
        ],
      }),
    };

    const [vehicles, total] = await Promise.all([
      prisma.vehicle.findMany({
        where,
        skip,
        take: parseInt(limit as string),
        orderBy: { createdAt: 'desc' },
        include: { serviceHistories: { take: 1, orderBy: { serviceDate: 'desc' } } },
      }),
      prisma.vehicle.count({ where }),
    ]);

    res.json({
      data: vehicles,
      meta: { total, page: parseInt(page as string), limit: parseInt(limit as string) },
    });
  } catch (error) {
    next(error);
  }
};

export const getVehicleById = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const vehicle = await prisma.vehicle.findFirst({
      where: { id: req.params.id, deletedAt: null },
      include: { serviceHistories: { orderBy: { serviceDate: 'desc' } } },
    });

    if (!vehicle) return res.status(404).json({ message: 'Vehicle not found' });
    res.json(vehicle);
  } catch (error) {
    next(error);
  }
};

export const createVehicle = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { customerId, brand, model, year, vin, licensePlate, mileage, fuelType, color, notes } = req.body;

    const vinExists = await prisma.vehicle.findFirst({ where: { vin, deletedAt: null } });
    if (vinExists) return res.status(409).json({ message: 'VIN already registered' });

    const plateExists = await prisma.vehicle.findFirst({ where: { licensePlate, deletedAt: null } });
    if (plateExists) return res.status(409).json({ message: 'License plate already registered' });

    const vehicle = await prisma.vehicle.create({
      data: { customerId, brand, model, year, vin, licensePlate, mileage, fuelType, color, notes },
    });

    await publishEvent('vehicle.created', { vehicleId: vehicle.id, customerId });
    res.status(201).json(vehicle);
  } catch (error) {
    next(error);
  }
};

export const updateVehicle = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.vehicle.findFirst({ where: { id: req.params.id, deletedAt: null } });
    if (!existing) return res.status(404).json({ message: 'Vehicle not found' });

    const vehicle = await prisma.vehicle.update({ where: { id: req.params.id }, data: req.body });
    await publishEvent('vehicle.updated', { vehicleId: vehicle.id });
    res.json(vehicle);
  } catch (error) {
    next(error);
  }
};

export const deleteVehicle = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.vehicle.findFirst({ where: { id: req.params.id, deletedAt: null } });
    if (!existing) return res.status(404).json({ message: 'Vehicle not found' });

    await prisma.vehicle.update({ where: { id: req.params.id }, data: { deletedAt: new Date() } });
    await publishEvent('vehicle.deleted', { vehicleId: req.params.id });
    res.status(204).send();
  } catch (error) {
    next(error);
  }
};

export const addServiceHistory = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const vehicle = await prisma.vehicle.findFirst({ where: { id: req.params.id, deletedAt: null } });
    if (!vehicle) return res.status(404).json({ message: 'Vehicle not found' });

    const history = await prisma.serviceHistory.create({
      data: { vehicleId: req.params.id, ...req.body },
    });

    await prisma.vehicle.update({ where: { id: req.params.id }, data: { mileage: req.body.mileage } });
    await publishEvent('vehicle.service_added', { vehicleId: req.params.id, serviceId: history.id });
    res.status(201).json(history);
  } catch (error) {
    next(error);
  }
};
