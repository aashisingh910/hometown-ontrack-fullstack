import { announcementRepository } from './announcement.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class AnnouncementService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { search, type, priority } = req.query;
    if (type) filter.type = type;
    if (priority) filter.priority = priority;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }, { description: { $regex: search, $options: 'i' } }];
    const { data, total } = await announcementRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const a = await announcementRepository.findById(id);
    if (!a) throw new Error('Announcement not found');
    return a;
  }
  async create(data: Record<string, unknown>, adminId: string) {
    return announcementRepository.create({ ...data, createdBy: adminId } as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const a = await announcementRepository.update(id, data as any);
    if (!a) throw new Error('Announcement not found');
    return a;
  }
  async delete(id: string) {
    const a = await announcementRepository.delete(id);
    if (!a) throw new Error('Announcement not found');
    return a;
  }
  async getReadStatus(id: string) {
    const a = await announcementRepository.findById(id);
    if (!a) throw new Error('Announcement not found');
    return { readCount: a.readBy.length, readBy: a.readBy };
  }
}
export const announcementService = new AnnouncementService();
