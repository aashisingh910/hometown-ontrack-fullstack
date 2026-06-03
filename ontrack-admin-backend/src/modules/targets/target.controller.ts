import { Request, Response } from 'express';
import { targetService } from './target.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getTargets = asyncHandler(async (req: Request, res: Response) => {
  const result = await targetService.getAll(req);
  return successResponse(res, 'Targets fetched successfully', result);
});

export const getTarget = asyncHandler(async (req: Request, res: Response) => {
  const target = await targetService.getById(String(req.params.id));
  return successResponse(res, 'Target fetched successfully', target);
});

export const getTargetSummary = asyncHandler(async (req: Request, res: Response) => {
  const result = await targetService.getSummary(req);
  return successResponse(res, 'Target summary fetched successfully', result);
});

export const createTarget = asyncHandler(async (req: Request, res: Response) => {
  const target = await targetService.create(req.body, req.user!.userId);
  return successResponse(res, 'Target created successfully', target, 201);
});

export const updateTarget = asyncHandler(async (req: Request, res: Response) => {
  const target = await targetService.update(String(req.params.id), req.body);
  return successResponse(res, 'Target updated successfully', target);
});

export const deleteTarget = asyncHandler(async (req: Request, res: Response) => {
  await targetService.delete(String(req.params.id));
  return successResponse(res, 'Target deleted successfully');
});

export const bulkImportTargets = asyncHandler(async (req: Request, res: Response) => {
  const result = await targetService.bulkImport(req.body.targets || [], req.user!.userId);
  return successResponse(res, 'Bulk import completed', result);
});
