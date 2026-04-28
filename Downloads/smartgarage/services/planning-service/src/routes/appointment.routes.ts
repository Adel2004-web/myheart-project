import { Router } from 'express';
import { body } from 'express-validator';
import { validate } from '../middleware/validate.middleware';
import {
  getAppointments,
  getAppointmentById,
  createAppointment,
  updateAppointment,
  updateAppointmentStatus,
  deleteAppointment,
  updateTask,
} from '../controllers/appointment.controller';

const router = Router();

const appointmentValidation = [
  body('customerId').notEmpty().withMessage('Customer ID required'),
  body('vehicleId').notEmpty().withMessage('Vehicle ID required'),
  body('title').trim().notEmpty().withMessage('Title required'),
  body('scheduledAt').isISO8601().withMessage('Valid date required'),
  body('estimatedDuration').optional().isInt({ min: 15 }),
];

const statusValidation = [
  body('status')
    .isIn(['SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'])
    .withMessage('Invalid status'),
];

router.get('/', getAppointments);
router.get('/:id', getAppointmentById);
router.post('/', appointmentValidation, validate, createAppointment);
router.put('/:id', validate, updateAppointment);
router.patch('/:id/status', statusValidation, validate, updateAppointmentStatus);
router.delete('/:id', deleteAppointment);
router.patch('/:id/tasks/:taskId', validate, updateTask);

export default router;
