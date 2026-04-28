import nodemailer from 'nodemailer';
import { prisma } from '../index';
import { logger } from '../config/logger';

const transporter = nodemailer.createTransport({
  host: process.env.SMTP_HOST || 'mailhog',
  port: parseInt(process.env.SMTP_PORT || '1025'),
  auth: process.env.SMTP_USER
    ? { user: process.env.SMTP_USER, pass: process.env.SMTP_PASS }
    : undefined,
});

async function sendEmail(to: string, subject: string, html: string): Promise<void> {
  await transporter.sendMail({
    from: '"SmartGarage" <noreply@smartgarage.com>',
    to, subject, html,
  });
}

async function createNotificationRecord(type: string, channel: string, recipient: string, subject: string, body: string, metadata?: object) {
  return prisma.notification.create({
    data: { type: type as any, channel: channel as any, recipient, subject, body, metadata },
  });
}

export async function handleAppointmentCreated(payload: any): Promise<void> {
  try {
    const { appointmentId, customerId, scheduledAt } = payload;
    const customerEmail = `customer-${customerId}@example.com`;

    const subject = 'Votre rendez-vous est confirmé — SmartGarage';
    const html = `
      <h2>Rendez-vous confirmé</h2>
      <p>Votre rendez-vous a été planifié pour le <strong>${new Date(scheduledAt).toLocaleString('fr-FR')}</strong>.</p>
      <p>Référence : <code>${appointmentId}</code></p>
      <p>À bientôt chez SmartGarage !</p>
    `;

    const notif = await createNotificationRecord(
      'APPOINTMENT_CREATED', 'EMAIL', customerEmail, subject, html,
      { appointmentId, customerId }
    );

    await sendEmail(customerEmail, subject, html);

    await prisma.notification.update({
      where: { id: notif.id },
      data: { status: 'SENT', sentAt: new Date() },
    });

    logger.info(`Appointment confirmation sent for ${appointmentId}`);
  } catch (error) {
    logger.error('Failed to send appointment created notification', error);
    throw error;
  }
}

export async function handleAppointmentCompleted(payload: any): Promise<void> {
  try {
    const { appointmentId, customerId } = payload;
    const customerEmail = `customer-${customerId}@example.com`;

    const subject = 'Votre véhicule est prêt — SmartGarage';
    const html = `
      <h2>Travaux terminés</h2>
      <p>Les travaux sur votre véhicule sont terminés. Vous pouvez venir le récupérer.</p>
      <p>Référence : <code>${appointmentId}</code></p>
      <p>Merci de votre confiance !</p>
    `;

    const notif = await createNotificationRecord(
      'APPOINTMENT_COMPLETED', 'EMAIL', customerEmail, subject, html,
      { appointmentId }
    );

    await sendEmail(customerEmail, subject, html);
    await prisma.notification.update({
      where: { id: notif.id },
      data: { status: 'SENT', sentAt: new Date() },
    });
  } catch (error) {
    logger.error('Failed to send completion notification', error);
    throw error;
  }
}

export async function handleAppointmentCancelled(payload: any): Promise<void> {
  try {
    const { appointmentId, customerId } = payload;
    const customerEmail = `customer-${customerId}@example.com`;

    const subject = 'Annulation de rendez-vous — SmartGarage';
    const html = `
      <h2>Rendez-vous annulé</h2>
      <p>Votre rendez-vous (réf: <code>${appointmentId}</code>) a été annulé.</p>
      <p>Contactez-nous pour replanifier.</p>
    `;

    const notif = await createNotificationRecord(
      'APPOINTMENT_CANCELLED', 'EMAIL', customerEmail, subject, html,
      { appointmentId }
    );

    await sendEmail(customerEmail, subject, html);
    await prisma.notification.update({
      where: { id: notif.id },
      data: { status: 'SENT', sentAt: new Date() },
    });
  } catch (error) {
    logger.error('Failed to send cancellation notification', error);
    throw error;
  }
}
