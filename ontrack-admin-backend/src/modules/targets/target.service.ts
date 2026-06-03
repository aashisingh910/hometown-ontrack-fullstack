import { targetRepository } from './target.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class TargetService {
  private buildFilter(req: Request) {
    const filter: Record<string, unknown> = {};
    const { status, storeId, region, targetType, month } = req.query;
    if (status) filter.status = status;
    if (storeId) filter.storeId = storeId;
    if (region) filter.region = region;
    if (targetType) filter.targetType = targetType;
    if (month) filter.month = month;
    return filter;
  }

  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter = this.buildFilter(req);
    const { data, total } = await targetRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getById(id: string) {
    const target = await targetRepository.findById(id);
    if (!target) throw new Error('Target not found');
    return target;
  }

  async getSummary(req: Request) {
    const filter = this.buildFilter(req);
    const summary = await targetRepository.aggregate([
      { $match: filter },
      {
        $group: {
          _id: '$targetType',
          avgAchievement: { $avg: '$percentage' },
          total: { $sum: 1 },
          completed: { $sum: { $cond: [{ $eq: ['$status', 'COMPLETED'] }, 1, 0] } },
          missed: { $sum: { $cond: [{ $eq: ['$status', 'MISSED'] }, 1, 0] } },
        },
      },
    ]);
    return summary;
  }

  async create(data: Record<string, unknown>, adminId: string) {
    const percentage =
      data.targetValue && Number(data.targetValue) > 0
        ? Math.round((Number(data.achievedValue || 0) / Number(data.targetValue)) * 100)
        : 0;
    return targetRepository.create({ ...data, percentage, createdBy: adminId } as any);
  }

  async update(id: string, data: Record<string, unknown>) {
    if (data.targetValue && data.achievedValue !== undefined) {
      (data as any).percentage = Math.round((Number(data.achievedValue) / Number(data.targetValue)) * 100);
    }
    const target = await targetRepository.update(id, data as any);
    if (!target) throw new Error('Target not found');
    return target;
  }

  async delete(id: string) {
    const target = await targetRepository.delete(id);
    if (!target) throw new Error('Target not found');
    return target;
  }

  async bulkImport(targets: Record<string, unknown>[], adminId: string) {
    const results = { success: 0, failed: 0, errors: [] as string[] };
    for (const t of targets) {
      try {
        await this.create(t, adminId);
        results.success++;
      } catch (err: any) {
        results.failed++;
        results.errors.push(err.message);
      }
    }
    return results;
  }
}

export const targetService = new TargetService();
