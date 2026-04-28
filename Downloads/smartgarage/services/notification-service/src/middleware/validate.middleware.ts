import { Request, Response, NextFunction } from 'express';

export const validate = (_req: Request, _res: Response, next: NextFunction) => {
  next();
};
