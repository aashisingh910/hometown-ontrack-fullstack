import { Request, Response } from 'express';
import { checklistService } from './checklist.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getChecklists = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklists fetched', await checklistService.getAll(req));
});
export const getChecklist = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklist fetched', await checklistService.getById(String(req.params.id)));
});
export const createChecklist = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklist created', await checklistService.create(req.body, req.user!.userId), 201);
});
export const updateChecklist = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklist updated', await checklistService.update(String(req.params.id), req.body));
});
export const deleteChecklist = asyncHandler(async (req: Request, res: Response) => {
  await checklistService.delete(String(req.params.id));
  return successResponse(res, 'Checklist deleted');
});
export const assignChecklist = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklist assigned', await checklistService.assign(String(req.params.id), req.body));
});
export const getAllSubmissions = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Submissions fetched', await checklistService.getAllSubmissions(req));
});
export const getChecklistSubmissions = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Submissions fetched', await checklistService.getSubmissionsByChecklist(String(req.params.id), req));
});
