import { regionRepository } from './region.repository';
import { StoreModel } from '../stores/store.model';
import { UserModel } from '../users/user.model';
import { TargetModel } from '../targets/target.model';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class RegionService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { search, status } = req.query;
    if (status) filter.status = status;
    if (search) {
      filter.$or = [
        { regionName: { $regex: search, $options: 'i' } },
        { zone: { $regex: search, $options: 'i' } },
      ];
    }
    const { data, total } = await regionRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getById(id: string) {
    const region = await regionRepository.findById(id);
    if (!region) throw new Error('Region not found');
    return region;
  }

  async create(data: Record<string, unknown>) {
    return regionRepository.create(data);
  }

  async update(id: string, data: Record<string, unknown>) {
    const region = await regionRepository.update(id, data);
    if (!region) throw new Error('Region not found');
    return region;
  }

  async delete(id: string) {
    const region = await regionRepository.delete(id);
    if (!region) throw new Error('Region not found');
    return region;
  }

  async getPerformance(id: string) {
    const region = await regionRepository.findById(id);
    if (!region) throw new Error('Region not found');

    const [totalStores, totalManagers, totalStaff, targetData] = await Promise.all([
      StoreModel.countDocuments({ region: region.regionName, status: 'ACTIVE' } as any),
      UserModel.countDocuments({ role: 'MANAGER', status: 'ACTIVE' } as any),
      UserModel.countDocuments({ role: 'STAFF', status: 'ACTIVE' } as any),
      TargetModel.find({ region: region.regionName, status: 'ACTIVE' } as any),
    ]);

    const avgTargetAchievement =
      targetData.length > 0
        ? Math.round(targetData.reduce((sum, t) => sum + t.percentage, 0) / targetData.length)
        : 0;

    return {
      regionName: region.regionName,
      zone: region.zone,
      totalStores,
      totalManagers,
      totalStaff,
      avgTargetAchievement,
    };
  }
}

export const regionService = new RegionService();
