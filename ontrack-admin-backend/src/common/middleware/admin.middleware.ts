import { Request, Response, NextFunction } from 'express';
import { Role } from '../constants/roles';
import { errorResponse } from '../utils/api-response';

export const adminMiddleware = (req: Request, res: Response, next: NextFunction): void => {
  if (!req.user || req.user.role !== Role.ADMIN) {
    errorResponse(res, 'Forbidden: Admin access required', null, 403);
    return;
  }
  next();
};
