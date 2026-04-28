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
    appointment: {
      findMany: jest.fn(), findUnique: jest.fn(), findFirst: jest.fn(),
      create: jest.fn(), update: jest.fn(), count: jest.fn(),
    },
    task: { findUnique: jest.fn(), update: jest.fn() },
  },
}));

import appointmentRoutes from '../routes/appointment.routes';
import { errorHandler } from '../middleware/error.middleware';
import { prisma } from '../index';

const mockAppt = prisma.appointment as jest.Mocked<typeof prisma.appointment>;

const app = express();
app.use(express.json());
app.use('/api/appointments', appointmentRoutes);
app.use(errorHandler);

const validAppointment = {
  customerId: 'c1', vehicleId: 'v1', title: 'Vidange',
  scheduledAt: new Date(Date.now() + 86400000).toISOString(), estimatedDuration: 60,
};

describe('Planning Service', () => {
  beforeEach(() => jest.clearAllMocks());

  describe('GET /api/appointments', () => {
    it('should return appointments', async () => {
      (mockAppt.findMany as jest.Mock).mockResolvedValue([{ id: '1', ...validAppointment, status: 'SCHEDULED', tasks: [] }]);
      (mockAppt.count as jest.Mock).mockResolvedValue(1);
      const res = await request(app).get('/api/appointments');
      expect(res.status).toBe(200);
      expect(res.body.data).toHaveLength(1);
    });

    it('should filter by status', async () => {
      (mockAppt.findMany as jest.Mock).mockResolvedValue([]);
      (mockAppt.count as jest.Mock).mockResolvedValue(0);
      await request(app).get('/api/appointments?status=SCHEDULED');
      expect(mockAppt.findMany).toHaveBeenCalledWith(
        expect.objectContaining({ where: expect.objectContaining({ status: 'SCHEDULED' }) })
      );
    });
  });

  describe('GET /api/appointments/:id', () => {
    it('should return appointment', async () => {
      (mockAppt.findUnique as jest.Mock).mockResolvedValue({ id: '1', ...validAppointment, status: 'SCHEDULED', tasks: [] });
      const res = await request(app).get('/api/appointments/1');
      expect(res.status).toBe(200);
    });

    it('should return 404', async () => {
      (mockAppt.findUnique as jest.Mock).mockResolvedValue(null);
      const res = await request(app).get('/api/appointments/x');
      expect(res.status).toBe(404);
    });
  });

  describe('POST /api/appointments', () => {
    it('should create appointment', async () => {
      (mockAppt.findFirst as jest.Mock).mockResolvedValue(null);
      (mockAppt.create as jest.Mock).mockResolvedValue({ id: '1', ...validAppointment, status: 'SCHEDULED', tasks: [] });
      const res = await request(app).post('/api/appointments').send(validAppointment);
      expect(res.status).toBe(201);
      expect(res.body.status).toBe('SCHEDULED');
    });

    it('should return 422 if fields missing', async () => {
      const res = await request(app).post('/api/appointments').send({ title: 'Test' });
      expect(res.status).toBe(422);
    });
  });

  describe('PATCH /api/appointments/:id/status', () => {
    it('should set startedAt when IN_PROGRESS', async () => {
      (mockAppt.findUnique as jest.Mock).mockResolvedValue({ id: '1', status: 'SCHEDULED' });
      (mockAppt.update as jest.Mock).mockResolvedValue({ id: '1', status: 'IN_PROGRESS', startedAt: new Date(), tasks: [] });
      const res = await request(app).patch('/api/appointments/1/status').send({ status: 'IN_PROGRESS' });
      expect(res.status).toBe(200);
      expect(mockAppt.update).toHaveBeenCalledWith(
        expect.objectContaining({ data: expect.objectContaining({ startedAt: expect.any(Date) }) })
      );
    });

    it('should return 422 for invalid status', async () => {
      const res = await request(app).patch('/api/appointments/1/status').send({ status: 'INVALID' });
      expect(res.status).toBe(422);
    });
  });

  describe('DELETE /api/appointments/:id', () => {
    it('should cancel appointment', async () => {
      (mockAppt.findUnique as jest.Mock).mockResolvedValue({ id: '1', customerId: 'c1', status: 'SCHEDULED' });
      (mockAppt.update as jest.Mock).mockResolvedValue({ id: '1', status: 'CANCELLED' });
      const res = await request(app).delete('/api/appointments/1');
      expect(res.status).toBe(204);
    });
  });
});
