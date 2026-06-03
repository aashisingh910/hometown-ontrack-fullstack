import { Response } from 'express';

export const successResponse = (
  res: Response,
  message: string,
  data: unknown = {},
  statusCode = 200
): Response => {
  return res.status(statusCode).json({
    success: true,
    message,
    data,
  });
};

export const errorResponse = (
  res: Response,
  message: string,
  error: unknown = null,
  statusCode = 400
): Response => {
  return res.status(statusCode).json({
    success: false,
    message,
    error,
  });
};
