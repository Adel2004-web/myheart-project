import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import { PrismaClient } from '@prisma/client';
import customerRoutes from './routes/customer.routes';
import { errorHandler } from './middleware/error.middleware';
import { connectRabbitMQ } from './config/rabbitmq';
import { logger } from './config/logger';

const app = express();
const PORT = process.env.PORT || 3001;

export const prisma = new PrismaClient();

app.use(helmet());
app.use(cors());
app.use(morgan('combined'));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'customer-service', timestamp: new Date() });
});

app.use('/api/customers', customerRoutes);
app.use(errorHandler);

async function bootstrap() {
  try {
    await prisma.$connect();
    logger.info('Connected to database');
    await connectRabbitMQ();
    app.listen(PORT, () => {
      logger.info(`Customer service running on port ${PORT}`);
    });
  } catch (error) {
    logger.error('Failed to start service', error);
    process.exit(1);
  }
}

bootstrap();

process.on('SIGTERM', async () => {
  await prisma.$disconnect();
  process.exit(0);
});
