import { Router } from 'express';
import { Request, Response, NextFunction } from 'express';
import { prisma } from '../index';

const router = Router();

const getNotifications = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { type, status, channel, page = '1', limit = '20' } = req.query;
    const skip = (parseInt(page as string) - 1) * parseInt(limit as string);

    const where: any = {
      ...(type && { type }),
      ...(status && { status }),
      ...(channel && { channel }),
    };

    const [notifications, total] = await Promise.all([
      prisma.notification.findMany({
        where, skip, take: parseInt(limit as string),
        orderBy: { createdAt: 'desc' },
      }),
      prisma.notification.count({ where }),
    ]);

    res.json({ data: notifications, meta: { total, page: parseInt(page as string) } });
  } catch (error) { next(error); }
};

const getNotificationById = async (req: Request, res: Response, next: NextFunction) => {
  try {
    const n = await prisma.notification.findUnique({ where: { id: req.params.id } });
    if (!n) return res.status(404).json({ message: 'Not found' });
    res.json(n);
  } catch (error) { next(error); }
};

router.get('/', getNotifications);
router.get('/:id', getNotificationById);

export default router;
