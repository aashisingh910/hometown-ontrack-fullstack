import { assignmentRepository } from './assignment.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import { DocumentStatus } from '../../common/constants/status';

export class AssignmentService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, search } = req.query;
    if (status) filter.status = status;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }];
    const { data, total } = await assignmentRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const a = await assignmentRepository.findById(id);
    if (!a) throw new Error('Assignment not found');
    return a;
  }
  async create(data: Record<string, unknown>, adminId: string) {
    return assignmentRepository.create({ ...data, createdBy: adminId } as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const a = await assignmentRepository.update(id, data as any);
    if (!a) throw new Error('Assignment not found');
    return a;
  }
  async delete(id: string) {
    const a = await assignmentRepository.delete(id);
    if (!a) throw new Error('Assignment not found');
    return a;
  }
  async assign(id: string, data: { userIds?: string[]; storeIds?: string[] }) {
    const update: Record<string, unknown> = {};
    if (data.userIds?.length) update.$addToSet = { assignedToUserIds: { $each: data.userIds } };
    if (data.storeIds?.length) update.$addToSet = { ...(update.$addToSet as object || {}), assignedStoreIds: { $each: data.storeIds } };
    return assignmentRepository.update(id, update as any);
  }
  async getSubmissions(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, assignmentId } = req.query;
    if (status) filter.status = status;
    if (assignmentId) filter.assignmentId = assignmentId;
    const { data, total } = await assignmentRepository.findSubmissions(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async approveSubmission(id: string, adminId: string, remarks?: string) {
    const sub = await assignmentRepository.findSubmissionById(id);
    if (!sub) throw new Error('Submission not found');
    return assignmentRepository.updateSubmission(id, { status: DocumentStatus.APPROVED, reviewedBy: adminId as any, reviewRemarks: remarks });
  }
  async rejectSubmission(id: string, adminId: string, remarks?: string) {
    const sub = await assignmentRepository.findSubmissionById(id);
    if (!sub) throw new Error('Submission not found');
    return assignmentRepository.updateSubmission(id, { status: DocumentStatus.REJECTED, reviewedBy: adminId as any, reviewRemarks: remarks });
  }
}

export const assignmentService = new AssignmentService();
