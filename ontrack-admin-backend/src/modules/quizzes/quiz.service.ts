import { quizRepository } from './quiz.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class QuizService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, courseId, search } = req.query;
    if (status) filter.status = status;
    if (courseId) filter.courseId = courseId;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }];
    const { data, total } = await quizRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const quiz = await quizRepository.findById(id);
    if (!quiz) throw new Error('Quiz not found');
    return quiz;
  }
  async create(data: Record<string, unknown>, adminId: string) {
    const totalMarks = Array.isArray(data.questions) ? data.questions.reduce((s: number, q: any) => s + (q.marks || 1), 0) : 0;
    return quizRepository.create({ ...data, totalMarks, createdBy: adminId } as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const quiz = await quizRepository.update(id, data as any);
    if (!quiz) throw new Error('Quiz not found');
    return quiz;
  }
  async delete(id: string) {
    const quiz = await quizRepository.delete(id);
    if (!quiz) throw new Error('Quiz not found');
    return quiz;
  }
  async getAllResults(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const { data, total } = await quizRepository.findAttempts({}, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getQuizResults(id: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const { data, total } = await quizRepository.findAttempts({ quizId: id }, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
}

export const quizService = new QuizService();
