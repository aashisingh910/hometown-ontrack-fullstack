import { Request, Response } from 'express';
import { quizService } from './quiz.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getQuizzes = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quizzes fetched successfully', await quizService.getAll(req));
});
export const getQuiz = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quiz fetched successfully', await quizService.getById(String(req.params.id)));
});
export const createQuiz = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quiz created successfully', await quizService.create(req.body, req.user!.userId), 201);
});
export const updateQuiz = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quiz updated successfully', await quizService.update(String(req.params.id), req.body));
});
export const deleteQuiz = asyncHandler(async (req: Request, res: Response) => {
  await quizService.delete(String(req.params.id));
  return successResponse(res, 'Quiz deleted successfully');
});
export const getAllResults = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quiz results fetched successfully', await quizService.getAllResults(req));
});
export const getQuizResults = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Quiz results fetched successfully', await quizService.getQuizResults(String(req.params.id), req));
});
