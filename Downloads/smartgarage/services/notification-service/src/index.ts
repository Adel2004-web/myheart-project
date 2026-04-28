import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import { PrismaClient } from '@prisma/client';
import notificationRoutes from './routes/notification.routes';
import { errorHandler } from './middleware/error.middleware';
import { connectRabbitMQ, subscribeToEvents } from './config/rabbitmq';
import { handleAppointmentCreated, handleAppointmentCompleted, handleAppointmentCancelled } from './consumers/appointment.consumer';
import { logger } from './config/logger';

const app = express();
const PORT = process.env.PORT || 3004;

export const prisma = new PrismaClient();

app.use(helmet());
app.use(cors());
app.use(morgan('combined'));
app.use(express.json());

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'notification-service', timestamp: new Date() });
});

app.use('/api/notifications', notificationRoutes);
app.use(errorHandler);

async function bootstrap() {
  await prisma.$connect();
  await connectRabbitMQ();

  await subscribeToEvents('appointment.created', handleAppointmentCreated);
  await subscribeToEvents('appointment.completed', handleAppointmentCompleted);
  await subscribeToEvents('appointment.cancelled', handleAppointmentCancelled);

  app.listen(PORT, () => logger.info(`Notification service running on port ${PORT}`));
}

bootstrap().catch((err) => { logger.error(err); process.exit(1); });
process.on('SIGTERM', async () => { await prisma.$disconnect(); process.exit(0); });
