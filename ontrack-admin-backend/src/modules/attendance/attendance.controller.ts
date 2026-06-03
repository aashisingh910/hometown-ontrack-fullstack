import { Request, Response } from 'express';
import { attendanceService } from './attendance.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getAttendance = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getAll(req);
  return successResponse(res, 'Attendance fetched successfully', result);
});

export const getAttendanceSummary = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getSummary(req);
  return successResponse(res, 'Attendance summary fetched successfully', result);
});

export const getAttendanceByStore = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getByStore(String(req.params.storeId), req);
  return successResponse(res, 'Store attendance fetched successfully', result);
});

export const getAttendanceByUser = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getByUser(String(req.params.userId), req);
  return successResponse(res, 'User attendance fetched successfully', result);
});

export const getLateAttendance = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getLateAttendance(req);
  return successResponse(res, 'Late attendance fetched successfully', result);
});

export const getCorrections = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.getCorrections(req);
  return successResponse(res, 'Corrections fetched successfully', result);
});

export const approveCorrection = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.approveCorrection(String(req.params.id), req.user!.userId);
  await createAuditLog(req, 'APPROVE_ATTENDANCE_CORRECTION', 'ATTENDANCE', String(req.params.id));
  return successResponse(res, 'Correction approved successfully', result);
});

export const rejectCorrection = asyncHandler(async (req: Request, res: Response) => {
  const result = await attendanceService.rejectCorrection(String(req.params.id), req.body.remarks as string | undefined);
  await createAuditLog(req, 'REJECT_ATTENDANCE_CORRECTION', 'ATTENDANCE', String(req.params.id));
  return successResponse(res, 'Correction rejected successfully', result);
});
