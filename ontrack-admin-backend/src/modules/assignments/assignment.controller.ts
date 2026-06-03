import { Request, Response } from 'express';
import { assignmentService } from './assignment.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getAssignments = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Assignments fetched', await assignmentService.getAll(req));
});
export const getAssignment = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Assignment fetched', await assignmentService.getById(String(req.params.id)));
});
export const createAssignment = asyncHandler(async (req: Request, res: Response) => {
  const a = await assignmentService.create(req.body, req.user!.userId);
  await createAuditLog(req, 'CREATE_ASSIGNMENT', 'ASSIGNMENTS', a._id.toString());
  return successResponse(res, 'Assignment created', a, 201);
});
export const updateAssignment = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Assignment updated', await assignmentService.update(String(req.params.id), req.body));
});
export const deleteAssignment = asyncHandler(async (req: Request, res: Response) => {
  await assignmentService.delete(String(req.params.id));
  return successResponse(res, 'Assignment deleted');
});
export const assignAssignment = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Assignment assigned', await assignmentService.assign(String(req.params.id), req.body));
});
export const getSubmissions = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Submissions fetched', await assignmentService.getSubmissions(req));
});
export const approveSubmission = asyncHandler(async (req: Request, res: Response) => {
  const s = await assignmentService.approveSubmission(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  return successResponse(res, 'Submission approved', s);
});
export const rejectSubmission = asyncHandler(async (req: Request, res: Response) => {
  const s = await assignmentService.rejectSubmission(String(req.params.id), req.user!.userId, req.body.remarks as string | undefined);
  return successResponse(res, 'Submission rejected', s);
});
