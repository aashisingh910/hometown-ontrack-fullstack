import { Request, Response } from 'express';
import { auditLogService } from './audit-log.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getAuditLogs = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Audit logs fetched', await auditLogService.getAll(req));
});
export const getAuditLog = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Audit log fetched', await auditLogService.getById(String(req.params.id)));
});
