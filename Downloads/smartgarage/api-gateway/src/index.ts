import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import rateLimit from 'express-rate-limit';
import proxy from 'express-http-proxy';
import { authMiddleware } from './middleware/auth.middleware';
import { logger } from './config/logger';

const app = express();
const PORT = process.env.PORT || 3000;

const SERVICES = {
  customer: process.env.CUSTOMER_SERVICE_URL || 'http://localhost:3001',
  vehicle:  process.env.VEHICLE_SERVICE_URL  || 'http://localhost:3002',
  planning: process.env.PLANNING_SERVICE_URL || 'http://localhost:3003',
  notification: process.env.NOTIFICATION_SERVICE_URL || 'http://localhost:3004',
};

app.use(helmet());
app.use(cors({ origin: process.env.ALLOWED_ORIGINS?.split(',') || '*' }));
app.use(morgan('combined'));
app.use(express.json());

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 200,
  message: { error: 'Too many requests, please try again later.' },
});
app.use(limiter);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'api-gateway', timestamp: new Date(), services: Object.keys(SERVICES) });
});

app.post('/api/auth/login', proxy(SERVICES.customer, {
  proxyReqPathResolver: () => '/api/auth/login',
}));

const proxyOptions = (pathPrefix: string) => ({
  proxyReqPathResolver: (req: express.Request) => req.url,
  proxyErrorHandler: (err: Error, res: express.Response) => {
    logger.error(`Proxy error for ${pathPrefix}:`, err.message);
    res.status(502).json({ error: 'Service temporarily unavailable' });
  },
});

app.use('/api/customers',     authMiddleware, proxy(SERVICES.customer, proxyOptions('customers')));
app.use('/api/vehicles',      authMiddleware, proxy(SERVICES.vehicle, proxyOptions('vehicles')));
app.use('/api/appointments',  authMiddleware, proxy(SERVICES.planning, proxyOptions('appointments')));
app.use('/api/notifications', authMiddleware, proxy(SERVICES.notification, proxyOptions('notifications')));

app.use((_req, res) => res.status(404).json({ error: 'Route not found' }));

app.listen(PORT, () => logger.info(`API Gateway running on port ${PORT}`));
