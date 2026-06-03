import { Request, Response } from 'express';
import { authService } from './auth.service';
import { successResponse, errorResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const login = asyncHandler(async (req: Request, res: Response) => {
  const { email, password } = req.body;
  const result = await authService.login(email, password);
  // Audit log after attaching user to req temporarily
  await createAuditLog({ ...req, user: { userId: result.user.id, email: result.user.email, role: result.user.role as any } } as any, 'ADMIN_LOGIN', 'AUTH', result.user.id);
  return successResponse(res, 'Login successful', result);
});

export const getMe = asyncHandler(async (req: Request, res: Response) => {
  const user = await authService.getMe(req.user!.userId);
  return successResponse(res, 'Profile fetched successfully', {
    id: (user as any)._id?.toString() ?? (user as any).id,
    full_name: (user as any).fullName,
    email: (user as any).email,
    role: (user as any).role,
  });
});

export const logout = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Logged out successfully');
});

export const changePassword = asyncHandler(async (req: Request, res: Response) => {
  const { currentPassword, newPassword } = req.body;
  await authService.changePassword(req.user!.userId, currentPassword, newPassword);
  return successResponse(res, 'Password changed successfully');
});
