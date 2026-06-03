import { Request, Response } from 'express';
import { leaveService } from './leave.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getLeaves = asyncHandler(async (req: Request, res: Response) => {
  const result = await leaveService.getAll(req);
  return successResponse(res, 'Leaves fetched successfully', result);
});

export const getLeaveSummary = asyncHandler(async (req: Request, res: Response) => {
  const result = await leaveService.getSummary(req);
  return successResponse(res, 'Leave summary fetched successfully', result);
});

export const getLeave = asyncHandler(async (req: Request, res: Response) => {
  const leave = await leaveService.getById(String(req.params.id));
  return successResponse(res, 'Leave fetched successfully', leave);
});

export const approveLeave = asyncHandler(async (req: Request, res: Response) => {
  const leave = await leaveService.approve(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  await createAuditLog(req, 'APPROVE_LEAVE', 'LEAVES', String(req.params.id));
  return successResponse(res, 'Leave approved successfully', leave);
});

export const rejectLeave = asyncHandler(async (req: Request, res: Response) => {
  const leave = await leaveService.reject(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  await createAuditLog(req, 'REJECT_LEAVE', 'LEAVES', String(req.params.id));
  return successResponse(res, 'Leave rejected successfully', leave);
});
