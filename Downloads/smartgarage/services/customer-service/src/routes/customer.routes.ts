import { Router } from 'express';
import { body } from 'express-validator';
import { validate } from '../middleware/validate.middleware';
import {
  getAllCustomers,
  getCustomerById,
  createCustomer,
  updateCustomer,
  deleteCustomer,
} from '../controllers/customer.controller';

const router = Router();

const customerValidation = [
  body('firstName').trim().notEmpty().withMessage('First name is required'),
  body('lastName').trim().notEmpty().withMessage('Last name is required'),
  body('email').isEmail().normalizeEmail().withMessage('Valid email is required'),
  body('phone').optional().isMobilePhone('any'),
];

router.get('/', getAllCustomers);
router.get('/:id', getCustomerById);
router.post('/', customerValidation, validate, createCustomer);
router.put('/:id', customerValidation, validate, updateCustomer);
router.delete('/:id', deleteCustomer);

export default router;
