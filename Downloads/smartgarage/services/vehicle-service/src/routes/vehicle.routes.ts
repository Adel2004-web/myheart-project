import { Router } from 'express';
import { body } from 'express-validator';
import { validate } from '../middleware/validate.middleware';
import {
  getVehicles,
  getVehicleById,
  createVehicle,
  updateVehicle,
  deleteVehicle,
  addServiceHistory,
} from '../controllers/vehicle.controller';

const router = Router();

const vehicleValidation = [
  body('customerId').notEmpty().withMessage('Customer ID is required'),
  body('brand').trim().notEmpty(),
  body('model').trim().notEmpty(),
  body('year').isInt({ min: 1900, max: new Date().getFullYear() + 1 }),
  body('vin').trim().notEmpty().isLength({ min: 17, max: 17 }),
  body('licensePlate').trim().notEmpty(),
];

const serviceValidation = [
  body('description').trim().notEmpty(),
  body('mileage').isInt({ min: 0 }),
  body('cost').isDecimal(),
  body('serviceDate').isISO8601(),
];

router.get('/', getVehicles);
router.get('/:id', getVehicleById);
router.post('/', vehicleValidation, validate, createVehicle);
router.put('/:id', validate, updateVehicle);
router.delete('/:id', deleteVehicle);
router.post('/:id/service-history', serviceValidation, validate, addServiceHistory);

export default router;
