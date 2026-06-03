import { Request, Response } from 'express';
import { documentService } from './document.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getDocuments = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Documents fetched', await documentService.getAll(req));
});
export const getPendingDocuments = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Pending documents fetched', await documentService.getPending(req));
});
export const getDocument = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Document fetched', await documentService.getById(String(req.params.id)));
});
export const approveDocument = asyncHandler(async (req: Request, res: Response) => {
  const d = await documentService.approve(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  await createAuditLog(req, 'APPROVE_DOCUMENT', 'DOCUMENTS', String(req.params.id));
  return successResponse(res, 'Document approved', d);
});
export const rejectDocument = asyncHandler(async (req: Request, res: Response) => {
  const d = await documentService.reject(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  await createAuditLog(req, 'REJECT_DOCUMENT', 'DOCUMENTS', String(req.params.id));
  return successResponse(res, 'Document rejected', d);
});
