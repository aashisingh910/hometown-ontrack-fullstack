import { checklistRepository } from './checklist.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class ChecklistService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, search, checklistType } = req.query;
    if (status) filter.status = status;
    if (checklistType) filter.checklistType = checklistType;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }];
    const { data, total } = await checklistRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const c = await checklistRepository.findById(id);
    if (!c) throw new Error('Checklist not found');
    return c;
  }
  async create(data: Record<string, unknown>, adminId: string) {
    return checklistRepository.create({ ...data, createdBy: adminId } as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const c = await checklistRepository.update(id, data as any);
    if (!c) throw new Error('Checklist not found');
    return c;
  }
  async delete(id: string) {
    const c = await checklistRepository.delete(id);
    if (!c) throw new Error('Checklist not found');
    return c;
  }
  async assign(id: string, data: { storeIds?: string[]; userIds?: string[]; role?: string }) {
    const update: Record<string, unknown> = {};
    if (data.storeIds?.length) update.$addToSet = { assignedStoreIds: { $each: data.storeIds } };
    if (data.userIds?.length) update.$addToSet = { ...(update.$addToSet as object || {}), assignedUserIds: { $each: data.userIds } };
    if (data.role) update.assignedRole = data.role;
    return checklistRepository.update(id, update as any);
  }
  async getAllSubmissions(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { storeId } = req.query;
    if (storeId) filter.storeId = storeId;
    const { data, total } = await checklistRepository.findSubmissions(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getSubmissionsByChecklist(id: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const { data, total } = await checklistRepository.findSubmissions({ checklistId: id }, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
}
export const checklistService = new ChecklistService();
