import { Request, Response } from 'express';
import { courseService } from './course.service';
import { normaliseCourseBody } from './course.validation';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getCourses = asyncHandler(async (req: Request, res: Response) => {
  const result = await courseService.getAll(req);
  return successResponse(res, 'Courses fetched successfully', result);
});
export const getCourse = asyncHandler(async (req: Request, res: Response) => {
  const course = await courseService.getById(String(req.params.id));
  return successResponse(res, 'Course fetched successfully', course);
});
export const createCourse = asyncHandler(async (req: Request, res: Response) => {
  const body = normaliseCourseBody(req.body);
  const course = await courseService.create(body, req.user ? String(req.user) : '6a1b63ba2ba0cb365e63c7bf');
 // await createAuditLog(req, 'CREATE_COURSE', 'COURSES', course._id.toString());
  return successResponse(res, 'Course created successfully', course, 201);
});
export const updateCourse = asyncHandler(async (req: Request, res: Response) => {
  const course = await courseService.update(String(req.params.id), req.body);
  return successResponse(res, 'Course updated successfully', course);
});
export const deleteCourse = asyncHandler(async (req: Request, res: Response) => {
  await courseService.delete(String(req.params.id));
  return successResponse(res, 'Course deleted successfully');
});
export const assignCourse = asyncHandler(async (req: Request, res: Response) => {
  const course = await courseService.assign(String(req.params.id), req.body);
  return successResponse(res, 'Course assigned successfully', course);
});
export const getCourseProgress = asyncHandler(async (req: Request, res: Response) => {
  const progress = await courseService.getProgress(String(req.params.id));
  return successResponse(res, 'Course progress fetched successfully', progress);
});
