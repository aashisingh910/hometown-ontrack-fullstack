import { storeRepository } from './store.repository';
import { AttendanceModel } from '../attendance/attendance.model';
import { TargetModel } from '../targets/target.model';
import { TicketModel } from '../tickets/ticket.model';
import { ChecklistModel } from '../checklists/checklist.model';
import { UserModel } from '../users/user.model';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class StoreService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { search, status, region } = req.query;

    if (status) filter.status = status;
    if (region) filter.region = region;
    if (search) {
      filter.$or = [
        { storeName: { $regex: search, $options: 'i' } },
        { storeCode: { $regex: search, $options: 'i' } },
        { city: { $regex: search, $options: 'i' } },
      ];
    }

    const { data, total } = await storeRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getById(id: string) {
    const store = await storeRepository.findById(id);
    if (!store) throw new Error('Store not found');
    return store;
  }

  async create(data: Record<string, unknown>) {
    return storeRepository.create(data);
  }

  async update(id: string, data: Record<string, unknown>) {
    const store = await storeRepository.update(id, data);
    if (!store) throw new Error('Store not found');
    return store;
  }

  async delete(id: string) {
    const store = await storeRepository.delete(id);
    if (!store) throw new Error('Store not found');
    return store;
  }

  async getStoreHealth(id: string) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const [totalStaff, presentToday, openTickets, activeChecklists, targetData] = await Promise.all([
      UserModel.countDocuments({ storeId: id, status: 'ACTIVE', role: 'STAFF' } as any),
      AttendanceModel.countDocuments({ storeId: id, date: { $gte: today }, status: 'PRESENT' } as any),
      TicketModel.countDocuments({ storeId: id, status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any),
      ChecklistModel.countDocuments({ assignedStoreIds: id, status: 'ACTIVE' } as any),
      TargetModel.findOne({ storeId: id, status: 'ACTIVE' } as any).sort({ createdAt: -1 }),
    ]);

    const attendancePercentage = totalStaff > 0 ? Math.round((presentToday / totalStaff) * 100) : 0;
    const targetAchievement = targetData ? targetData.percentage : 0;

    let riskLevel: 'LOW' | 'MEDIUM' | 'HIGH' = 'LOW';
    if (attendancePercentage < 60 || openTickets > 5) riskLevel = 'HIGH';
    else if (attendancePercentage < 80 || openTickets > 2) riskLevel = 'MEDIUM';

    return {
      attendancePercentage,
      targetAchievement,
      openTickets,
      pendingChecklists: activeChecklists,
      activeStaff: totalStaff,
      riskLevel,
    };
  }
}

export const storeService = new StoreService();
