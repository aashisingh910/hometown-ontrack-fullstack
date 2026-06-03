
import { TargetModel, ITarget } from './target.model';


export class TargetRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      TargetModel.find(filter)
        .populate('storeId', 'storeName storeCode')
        .populate('assignedToUserId', 'fullName employeeCode')
        .skip(skip).limit(limit).sort({ createdAt: -1 }),
      TargetModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return TargetModel.findById(id).populate('storeId', 'storeName').populate('assignedToUserId', 'fullName');
  }

  async create(data: Partial<ITarget>) {
    return TargetModel.create(data);
  }

  async update(id: string, data: Partial<ITarget>) {
    return TargetModel.findByIdAndUpdate(id, data, { new: true });
  }

  async delete(id: string) {
    return TargetModel.findByIdAndDelete(id);
  }

  async aggregate(pipeline: object[]) {
    return TargetModel.aggregate(pipeline as any);
  }
}

export const targetRepository = new TargetRepository();
