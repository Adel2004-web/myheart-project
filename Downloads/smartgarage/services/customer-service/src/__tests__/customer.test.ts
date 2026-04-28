import express from 'express';
import request from 'supertest';

// ─── Mocks (doivent être déclarés AVANT les imports qui en dépendent) ─────────
jest.mock('../config/rabbitmq', () => ({
  publishEvent: jest.fn().mockResolvedValue(undefined),
  connectRabbitMQ: jest.fn().mockResolvedValue(undefined),
}));
jest.mock('../config/logger', () => ({
  logger: { info: jest.fn(), error: jest.fn(), warn: jest.fn() },
}));
jest.mock('../index', () => ({
  prisma: {
    customer: {
      findMany: jest.fn(),
      findFirst: jest.fn(),
      create: jest.fn(),
      update: jest.fn(),
      count: jest.fn(),
    },
  },
}));

import customerRoutes from '../routes/customer.routes';
import { errorHandler } from '../middleware/error.middleware';
import { prisma } from '../index';

const mockCustomer = prisma.customer as jest.Mocked<typeof prisma.customer>;

const app = express();
app.use(express.json());
app.use('/api/customers', customerRoutes);
app.use(errorHandler);

describe('Customer Service', () => {
  beforeEach(() => jest.clearAllMocks());

  describe('GET /api/customers', () => {
    it('should return paginated customers', async () => {
      (mockCustomer.findMany as jest.Mock).mockResolvedValue([
        { id: '1', firstName: 'Adel', lastName: 'Mayara', email: 'adel@test.com', createdAt: new Date() },
      ]);
      (mockCustomer.count as jest.Mock).mockResolvedValue(1);

      const res = await request(app).get('/api/customers');
      expect(res.status).toBe(200);
      expect(res.body.data).toHaveLength(1);
      expect(res.body.meta.total).toBe(1);
    });

    it('should support pagination', async () => {
      (mockCustomer.findMany as jest.Mock).mockResolvedValue([]);
      (mockCustomer.count as jest.Mock).mockResolvedValue(50);

      const res = await request(app).get('/api/customers?page=2&limit=10');
      expect(res.status).toBe(200);
      expect(res.body.meta.page).toBe(2);
    });
  });

  describe('GET /api/customers/:id', () => {
    it('should return a customer by id', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue(
        { id: '1', firstName: 'Adel', lastName: 'Mayara', email: 'adel@test.com' }
      );
      const res = await request(app).get('/api/customers/1');
      expect(res.status).toBe(200);
      expect(res.body.id).toBe('1');
    });

    it('should return 404 if not found', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue(null);
      const res = await request(app).get('/api/customers/nonexistent');
      expect(res.status).toBe(404);
    });
  });

  describe('POST /api/customers', () => {
    const validCustomer = { firstName: 'Adel', lastName: 'Mayara', email: 'adel@test.com' };

    it('should create a customer successfully', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue(null);
      (mockCustomer.create as jest.Mock).mockResolvedValue({ id: '1', ...validCustomer, createdAt: new Date() });

      const res = await request(app).post('/api/customers').send(validCustomer);
      expect(res.status).toBe(201);
      expect(res.body.email).toBe('adel@test.com');
    });

    it('should return 409 if email already exists', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue({ id: '1', ...validCustomer });
      const res = await request(app).post('/api/customers').send(validCustomer);
      expect(res.status).toBe(409);
    });

    it('should return 422 if required fields missing', async () => {
      const res = await request(app).post('/api/customers').send({ email: 'test@test.com' });
      expect(res.status).toBe(422);
    });
  });

  describe('DELETE /api/customers/:id', () => {
    it('should soft delete a customer', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue({ id: '1' });
      (mockCustomer.update as jest.Mock).mockResolvedValue({ id: '1', deletedAt: new Date() });

      const res = await request(app).delete('/api/customers/1');
      expect(res.status).toBe(204);
    });

    it('should return 404 if not found', async () => {
      (mockCustomer.findFirst as jest.Mock).mockResolvedValue(null);
      const res = await request(app).delete('/api/customers/nonexistent');
      expect(res.status).toBe(404);
    });
  });
});
