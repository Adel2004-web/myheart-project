import amqp, { ChannelModel, Channel } from 'amqplib';
import { logger } from './logger';

let connection: ChannelModel;
let channel: Channel;

export async function connectRabbitMQ(): Promise<void> {
  const url = process.env.RABBITMQ_URL || 'amqp://admin:admin@localhost:5672';
  connection = await amqp.connect(url);
  channel = await connection.createChannel();
  await channel.assertExchange('smartgarage', 'topic', { durable: true });
  logger.info('Notification service connected to RabbitMQ');

  connection.on('error', (err: Error) => {
    logger.error('RabbitMQ error', err);
    setTimeout(connectRabbitMQ, 5000);
  });
}

export async function publishEvent(routingKey: string, payload: object): Promise<void> {
  if (!channel) return;
  channel.publish(
    'smartgarage',
    routingKey,
    Buffer.from(JSON.stringify({ ...payload, timestamp: new Date() })),
    { persistent: true }
  );
}

export async function subscribeToEvents(
  routingKey: string,
  handler: (payload: any) => Promise<void>
): Promise<void> {
  const queueName = `notification.${routingKey}`;
  await channel.assertQueue(queueName, { durable: true });
  await channel.bindQueue(queueName, 'smartgarage', routingKey);
  channel.prefetch(1);

  channel.consume(queueName, async (msg) => {
    if (!msg) return;
    try {
      const payload = JSON.parse(msg.content.toString());
      await handler(payload);
      channel.ack(msg);
    } catch (err) {
      logger.error(`Error processing ${routingKey}`, err);
      channel.nack(msg, false, false);
    }
  });

  logger.info(`Subscribed to: ${routingKey}`);
}
