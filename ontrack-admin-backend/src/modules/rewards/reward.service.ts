import { rewardRepository } from './reward.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class RewardService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { rewardType, search } = req.query;
    if (rewardType) filter.rewardType = rewardType;
    if (search) filter.$or = [{ title: { $regex: search, $options: 'i' } }];
    const { data, total } = await rewardRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const r = await rewardRepository.findById(id);
    if (!r) throw new Error('Reward not found');
    return r;
  }
  async create(data: Record<string, unknown>) {
    return rewardRepository.create(data as any);
  }
  async update(id: string, data: Record<string, unknown>) {
    const r = await rewardRepository.update(id, data as any);
    if (!r) throw new Error('Reward not found');
    return r;
  }
  async delete(id: string) {
    const r = await rewardRepository.delete(id);
    if (!r) throw new Error('Reward not found');
    return r;
  }
  async assign(data: { userId: string; rewardType: string; title: string; points?: number; issuedBy: string }) {
    return rewardRepository.create({ ...data, assignedTo: data.userId, issuedAt: new Date() } as any);
  }
}
export const rewardService = new RewardService();
