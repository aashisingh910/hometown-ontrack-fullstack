
import { RewardModel, IReward } from './reward.model';


export class RewardRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      RewardModel.find(filter).populate('assignedTo','fullName employeeCode').populate('issuedBy','fullName').skip(skip).limit(limit).sort({ issuedAt: -1 }),
      RewardModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return RewardModel.findById(id).populate('assignedTo','fullName').populate('issuedBy','fullName'); }
  async create(data: Partial<IReward>) { return RewardModel.create(data); }
  async update(id: string, data: Partial<IReward>) { return RewardModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return RewardModel.findByIdAndDelete(id); }
}
export const rewardRepository = new RewardRepository();
