import { Request, Response, NextFunction } from 'express';
import { prisma } from '../index';
import { publishEvent } from '../config/rabbitmq';
import { logger } from '../config/logger';

export const getAllCustomers = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { search, page = '1', limit = '20' } = req.query;
    const skip = (parseInt(page as string) - 1) * parseInt(limit as string);

    const where = {
      deletedAt: null,
      ...(search && {
        OR: [
          { firstName: { contains: search as string } },
          { lastName: { contains: search as string } },
          { email: { contains: search as string } },
          { phone: { contains: search as string } },
        ],
      }),
    };

    const [customers, total] = await Promise.all([
      prisma.customer.findMany({
        where,
        skip,
        take: parseInt(limit as string),
        orderBy: { createdAt: 'desc' },
      }),
      prisma.customer.count({ where }),
    ]);

    res.json({
      data: customers,
      meta: {
        total,
        page: parseInt(page as string),
        limit: parseInt(limit as string),
        totalPages: Math.ceil(total / parseInt(limit as string)),
      },
    });
  } catch (error) {
    next(error);
  }
};

export const getCustomerById = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const customer = await prisma.customer.findFirst({
      where: { id: req.params.id, deletedAt: null },
    });

    if (!customer) {
      return res.status(404).json({ message: 'Customer not found' });
    }

    res.json(customer);
  } catch (error) {
    next(error);
  }
};

export const createCustomer = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { firstName, lastName, email, phone, address, city, postalCode } = req.body;

    const existing = await prisma.customer.findFirst({ where: { email, deletedAt: null } });
    if (existing) {
      return res.status(409).json({ message: 'Email already in use' });
    }

    const customer = await prisma.customer.create({
      data: { firstName, lastName, email, phone, address, city, postalCode },
    });

    await publishEvent('customer.created', { customerId: customer.id, email: customer.email });
    logger.info(`Customer created: ${customer.id}`);

    res.status(201).json(customer);
  } catch (error) {
    next(error);
  }
};

export const updateCustomer = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.customer.findFirst({
      where: { id: req.params.id, deletedAt: null },
    });

    if (!existing) {
      return res.status(404).json({ message: 'Customer not found' });
    }

    const customer = await prisma.customer.update({
      where: { id: req.params.id },
      data: req.body,
    });

    await publishEvent('customer.updated', { customerId: customer.id });
    res.json(customer);
  } catch (error) {
    next(error);
  }
};

export const deleteCustomer = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const existing = await prisma.customer.findFirst({
      where: { id: req.params.id, deletedAt: null },
    });

    if (!existing) {
      return res.status(404).json({ message: 'Customer not found' });
    }

    await prisma.customer.update({
      where: { id: req.params.id },
      data: { deletedAt: new Date() },
    });

    await publishEvent('customer.deleted', { customerId: req.params.id });
    res.status(204).send();
  } catch (error) {
    next(error);
  }
};
