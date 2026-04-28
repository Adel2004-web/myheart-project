import express from 'express';
import request from 'supertest';
import jwt from 'jsonwebtoken';
import { authMiddleware } from '../middleware/auth.middleware';

jest.mock('../config/logger', () => ({
  logger: { info: jest.fn(), error: jest.fn(), warn: jest.fn() },
}));

const JWT_SECRET = 'test_secret';
process.env.JWT_SECRET = JWT_SECRET;

const app = express();
app.use(express.json());

app.get('/protected', authMiddleware, (req, res) => {
  res.json({ message: 'ok', userId: req.headers['x-user-id'] });
});

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'api-gateway' });
});

describe('API Gateway', () => {
  describe('Health check', () => {
    it('should return ok', async () => {
      const res = await request(app).get('/health');
      expect(res.status).toBe(200);
      expect(res.body.status).toBe('ok');
    });
  });

  describe('Auth Middleware', () => {
    it('should reject request without Authorization header', async () => {
      const res = await request(app).get('/protected');
      expect(res.status).toBe(401);
      expect(res.body.error).toContain('Missing');
    });

    it('should reject request with invalid Bearer format', async () => {
      const res = await request(app)
        .get('/protected')
        .set('Authorization', 'InvalidToken');
      expect(res.status).toBe(401);
    });

    it('should accept mock-jwt-token in dev mode', async () => {
      const res = await request(app)
        .get('/protected')
        .set('Authorization', 'Bearer mock-jwt-token');
      expect(res.status).toBe(200);
      expect(res.body.userId).toBe('1');
    });

    it('should accept valid JWT token', async () => {
      const token = jwt.sign(
        { id: 'user-1', email: 'test@test.com', role: 'admin' },
        JWT_SECRET,
        { expiresIn: '1h' }
      );

      const res = await request(app)
        .get('/protected')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.userId).toBe('user-1');
    });

    it('should reject expired JWT token', async () => {
      const token = jwt.sign(
        { id: 'user-1', email: 'test@test.com', role: 'admin' },
        JWT_SECRET,
        { expiresIn: '-1s' }
      );

      const res = await request(app)
        .get('/protected')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(401);
      expect(res.body.error).toContain('Invalid');
    });

    it('should reject token with wrong secret', async () => {
      const token = jwt.sign(
        { id: 'user-1', email: 'test@test.com', role: 'admin' },
        'wrong_secret'
      );

      const res = await request(app)
        .get('/protected')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(401);
    });

    it('should inject user headers from JWT payload', async () => {
      const token = jwt.sign(
        { id: 'user-42', email: 'admin@test.com', role: 'admin' },
        JWT_SECRET
      );

      const res = await request(app)
        .get('/protected')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.userId).toBe('user-42');
    });
  });
});
