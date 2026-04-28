import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import { PrismaClient } from '@prisma/client';
import appointmentRoutes from './routes/appointment.routes';
import { errorHandler } from './middleware/error.middleware';
import { connectRabbitMQ } from './config/rabbitmq';
import { logger } from './config/logger';

const app = express();
const PORT = process.env.PORT || 3003;

export const prisma = new PrismaClient();

app.use(helmet());
app.use(cors());
app.use(morgan('combined'));
app.use(express.json());

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'planning-service', timestamp: new Date() });
});

app.use('/api/appointments', appointmentRoutes);
app.use(errorHandler);

async function bootstrap() {
  await prisma.$connect();
  await connectRabbitMQ();
  app.listen(PORT, () => logger.info(`Planning service running on port ${PORT}`));
}

bootstrap().catch((err) => { logger.error(err); process.exit(1); });
process.on('SIGTERM', async () => { await prisma.$disconnect(); process.exit(0); });
