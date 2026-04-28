import express from 'express';
import request from 'supertest';

jest.mock('../config/rabbitmq', () => ({
  publishEvent: jest.fn().mockResolvedValue(undefined),
  connectRabbitMQ: jest.fn().mockResolvedValue(undefined),
}));
jest.mock('../config/logger', () => ({
  logger: { info: jest.fn(), error: jest.fn(), warn: jest.fn() },
}));
jest.mock('../index', () => ({
  prisma: {
    vehicle: {
      findMany: jest.fn(), findFirst: jest.fn(),
      create: jest.fn(), update: jest.fn(), count: jest.fn(),
    },
    serviceHistory: { create: jest.fn() },
  },
}));

import vehicleRoutes from '../routes/vehicle.routes';
import { errorHandler } from '../middleware/error.middleware';
import { prisma } from '../index';

const mockVehicle = prisma.vehicle as jest.Mocked<typeof prisma.vehicle>;
const mockHistory = prisma.serviceHistory as jest.Mocked<typeof prisma.serviceHistory>;

const app = express();
app.use(express.json());
app.use('/api/vehicles', vehicleRoutes);
app.use(errorHandler);

const validVehicle = {
  customerId: 'c1', brand: 'Renault', model: 'Clio', year: 2020,
  vin: '12345678901234567', licensePlate: 'AB-123-CD', mileage: 45000, fuelType: 'GASOLINE',
};

describe('Vehicle Service', () => {
  beforeEach(() => jest.clearAllMocks());

  describe('GET /api/vehicles', () => {
    it('should return paginated vehicles', async () => {
      (mockVehicle.findMany as jest.Mock).mockResolvedValue([{ id: '1', ...validVehicle, serviceHistories: [] }]);
      (mockVehicle.count as jest.Mock).mockResolvedValue(1);
      const res = await request(app).get('/api/vehicles');
      expect(res.status).toBe(200);
      expect(res.body.data).toHaveLength(1);
    });

    it('should filter by customerId', async () => {
      (mockVehicle.findMany as jest.Mock).mockResolvedValue([]);
      (mockVehicle.count as jest.Mock).mockResolvedValue(0);
      await request(app).get('/api/vehicles?customerId=c1');
      expect(mockVehicle.findMany).toHaveBeenCalledWith(
        expect.objectContaining({ where: expect.objectContaining({ customerId: 'c1' }) })
      );
    });
  });

  describe('GET /api/vehicles/:id', () => {
    it('should return vehicle with history', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValue({ id: '1', ...validVehicle, serviceHistories: [] });
      const res = await request(app).get('/api/vehicles/1');
      expect(res.status).toBe(200);
    });

    it('should return 404 if not found', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValue(null);
      const res = await request(app).get('/api/vehicles/x');
      expect(res.status).toBe(404);
    });
  });

  describe('POST /api/vehicles', () => {
    it('should create a vehicle', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValue(null);
      (mockVehicle.create as jest.Mock).mockResolvedValue({ id: '1', ...validVehicle });
      const res = await request(app).post('/api/vehicles').send(validVehicle);
      expect(res.status).toBe(201);
    });

    it('should return 409 if VIN exists', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValueOnce({ id: 'existing' });
      const res = await request(app).post('/api/vehicles').send(validVehicle);
      expect(res.status).toBe(409);
    });

    it('should return 422 if VIN too short', async () => {
      const res = await request(app).post('/api/vehicles').send({ ...validVehicle, vin: 'SHORT' });
      expect(res.status).toBe(422);
    });
  });

  describe('DELETE /api/vehicles/:id', () => {
    it('should soft delete', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValue({ id: '1' });
      (mockVehicle.update as jest.Mock).mockResolvedValue({ id: '1', deletedAt: new Date() });
      const res = await request(app).delete('/api/vehicles/1');
      expect(res.status).toBe(204);
    });
  });

  describe('POST /api/vehicles/:id/service-history', () => {
    it('should add service history', async () => {
      (mockVehicle.findFirst as jest.Mock).mockResolvedValue({ id: '1' });
      (mockHistory.create as jest.Mock).mockResolvedValue({ id: 'h1', description: 'Vidange' });
      (mockVehicle.update as jest.Mock).mockResolvedValue({ id: '1' });
      const res = await request(app).post('/api/vehicles/1/service-history').send({
        description: 'Vidange', mileage: 46000, cost: '80.00', serviceDate: new Date().toISOString(),
      });
      expect(res.status).toBe(201);
    });
  });
});
