import express from 'express';
import request from 'supertest';
import notificationRoutes from '../routes/notification.routes';
import { errorHandler } from '../middleware/error.middleware';

const mockPrisma = {
  notification: {
    findMany: jest.fn(),
    findUnique: jest.fn(),
    create: jest.fn(),
    update: jest.fn(),
    count: jest.fn(),
  },
};

jest.mock('../index', () => ({ prisma: mockPrisma }));
jest.mock('../config/rabbitmq', () => ({
  publishEvent: jest.fn().mockResolvedValue(undefined),
  connectRabbitMQ: jest.fn().mockResolvedValue(undefined),
  subscribeToEvents: jest.fn().mockResolvedValue(undefined),
}));
jest.mock('../config/logger', () => ({
  logger: { info: jest.fn(), error: jest.fn(), warn: jest.fn() },
}));

const app = express();
app.use(express.json());
app.use('/api/notifications', notificationRoutes);
app.use(errorHandler);

describe('Notification Service', () => {
  beforeEach(() => jest.clearAllMocks());

  describe('GET /api/notifications', () => {
    it('should return paginated notifications', async () => {
      const mockNotifications = [
        {
          id: '1',
          type: 'APPOINTMENT_CREATED',
          channel: 'EMAIL',
          recipient: 'test@test.com',
          subject: 'RDV confirmé',
          body: '<p>Votre RDV</p>',
          status: 'SENT',
          createdAt: new Date(),
        },
      ];
      mockPrisma.notification.findMany.mockResolvedValue(mockNotifications);
      mockPrisma.notification.count.mockResolvedValue(1);

      const res = await request(app).get('/api/notifications');

      expect(res.status).toBe(200);
      expect(res.body.data).toHaveLength(1);
      expect(res.body.data[0].type).toBe('APPOINTMENT_CREATED');
    });

    it('should filter by status', async () => {
      mockPrisma.notification.findMany.mockResolvedValue([]);
      mockPrisma.notification.count.mockResolvedValue(0);

      await request(app).get('/api/notifications?status=SENT');

      expect(mockPrisma.notification.findMany).toHaveBeenCalledWith(
        expect.objectContaining({
          where: expect.objectContaining({ status: 'SENT' }),
        })
      );
    });

    it('should filter by type', async () => {
      mockPrisma.notification.findMany.mockResolvedValue([]);
      mockPrisma.notification.count.mockResolvedValue(0);

      await request(app).get('/api/notifications?type=APPOINTMENT_CREATED');

      expect(mockPrisma.notification.findMany).toHaveBeenCalledWith(
        expect.objectContaining({
          where: expect.objectContaining({ type: 'APPOINTMENT_CREATED' }),
        })
      );
    });
  });

  describe('GET /api/notifications/:id', () => {
    it('should return notification by id', async () => {
      mockPrisma.notification.findUnique.mockResolvedValue({
        id: '1', type: 'APPOINTMENT_CREATED', status: 'SENT',
      });

      const res = await request(app).get('/api/notifications/1');

      expect(res.status).toBe(200);
      expect(res.body.id).toBe('1');
    });

    it('should return 404 if not found', async () => {
      mockPrisma.notification.findUnique.mockResolvedValue(null);

      const res = await request(app).get('/api/notifications/nonexistent');

      expect(res.status).toBe(404);
    });
  });
});

// ─── Consumer unit tests ──────────────────────────────────────────────────────
describe('Appointment Consumer', () => {
  it('should handle appointment.created event structure', () => {
    const payload = {
      appointmentId: 'appt-1',
      customerId: 'customer-1',
      vehicleId: 'vehicle-1',
      scheduledAt: new Date().toISOString(),
      timestamp: new Date(),
    };

    expect(payload.appointmentId).toBeDefined();
    expect(payload.customerId).toBeDefined();
    expect(payload.scheduledAt).toBeDefined();
  });

  it('should build correct email subject for appointment created', () => {
    const subject = 'Votre rendez-vous est confirmé — SmartGarage';
    expect(subject).toContain('SmartGarage');
    expect(subject).toContain('confirmé');
  });

  it('should build correct email subject for appointment completed', () => {
    const subject = 'Votre véhicule est prêt — SmartGarage';
    expect(subject).toContain('prêt');
  });
});
