import { Request, Response, NextFunction } from 'express';
import { ZodSchema } from 'zod';

export const validate =
  (schema: ZodSchema) =>
  (req: Request, res: Response, next: NextFunction): void => {
    const result = schema.safeParse(req.body);
    if (!result.success) {
      res.status(422).json({
        success: false,
        message: 'Validation failed',
        error: result.error.issues.map((e: any) => ({ field: e.path.join('.'), message: e.message })),
      });
      return;
    }
    req.body = result.data;
    next();
  };
