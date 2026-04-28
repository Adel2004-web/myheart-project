import amqp, { ChannelModel, Channel } from 'amqplib';
import { logger } from './logger';

let connection: ChannelModel;
let channel: Channel;

export async function connectRabbitMQ(): Promise<void> {
  const url = process.env.RABBITMQ_URL || 'amqp://admin:admin@localhost:5672';
  connection = await amqp.connect(url);
  channel = await connection.createChannel();
  await channel.assertExchange('smartgarage', 'topic', { durable: true });
  logger.info('Connected to RabbitMQ');

  connection.on('error', (err: Error) => {
    logger.error('RabbitMQ connection error', err);
    setTimeout(connectRabbitMQ, 5000);
  });
}

export async function publishEvent(routingKey: string, payload: object): Promise<void> {
  if (!channel) {
    logger.warn('RabbitMQ channel not ready, skipping event publish');
    return;
  }
  channel.publish(
    'smartgarage',
    routingKey,
    Buffer.from(JSON.stringify({ ...payload, timestamp: new Date() })),
    { persistent: true }
  );
  logger.info(`Event published: ${routingKey}`);
}
