
import { AnnouncementModel, IAnnouncement } from './announcement.model';


export class AnnouncementRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      AnnouncementModel.find(filter).populate('createdBy','fullName').skip(skip).limit(limit).sort({ createdAt: -1 }),
      AnnouncementModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return AnnouncementModel.findById(id).populate('createdBy','fullName'); }
  async create(data: Partial<IAnnouncement>) { return AnnouncementModel.create(data); }
  async update(id: string, data: Partial<IAnnouncement>) { return AnnouncementModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return AnnouncementModel.findByIdAndDelete(id); }
}
export const announcementRepository = new AnnouncementRepository();
