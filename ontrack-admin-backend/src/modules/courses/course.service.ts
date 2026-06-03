import { courseRepository } from './course.repository';
import { QuizAttemptModel } from '../quizzes/quiz.model';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class CourseService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, search, category } = req.query;
    if (status) filter.status = status;
    if (category) filter.category = category;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }, { description: { $regex: search, $options: 'i' } }];
    const { data, total } = await courseRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const course = await courseRepository.findById(id);
    if (!course) throw new Error('Course not found');
    return course;
  }
  async create(data: Record<string, unknown>, adminId: string) {
    return courseRepository.create({ ...data, createdBy: adminId } as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const course = await courseRepository.update(id, data as any);
    if (!course) throw new Error('Course not found');
    return course;
  }
  async delete(id: string) {
    const course = await courseRepository.delete(id);
    if (!course) throw new Error('Course not found');
    return course;
  }
  async assign(id: string, data: { userIds?: string[]; storeIds?: string[]; role?: string }) {
    const update: Record<string, unknown> = {};
    if (data.userIds) update.$addToSet = { assignedUserIds: { $each: data.userIds } };
    if (data.storeIds) update.$addToSet = { ...(update.$addToSet as object || {}), assignedStoreIds: { $each: data.storeIds } };
    if (data.role) update.assignedRole = data.role;
    return courseRepository.update(id, update as any);
  }
  async getProgress(id: string) {
    const attempts = await QuizAttemptModel.find({ courseId: id });
    const passed = attempts.filter(a => a.passed).length;
    return { totalAttempts: attempts.length, passed, failed: attempts.length - passed, passRate: attempts.length > 0 ? Math.round((passed / attempts.length) * 100) : 0 };
  }
}

export const courseService = new CourseService();
