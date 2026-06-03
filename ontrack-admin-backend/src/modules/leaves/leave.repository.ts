
import { LeaveModel, ILeave } from './leave.model';


export class LeaveRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      LeaveModel.find(filter)
        .populate('userId', 'fullName employeeCode')
        .populate('storeId', 'storeName storeCode')
        .populate('approvedBy', 'fullName')
        .skip(skip).limit(limit).sort({ createdAt: -1 }),
      LeaveModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return LeaveModel.findById(id)
      .populate('userId', 'fullName employeeCode')
      .populate('storeId', 'storeName');
  }

  async update(id: string, data: Partial<ILeave>) {
    return LeaveModel.findByIdAndUpdate(id, data, { new: true });
  }

  async countByStatus(filter: any) {
    return LeaveModel.aggregate([
      { $match: filter },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]);
  }
}

export const leaveRepository = new LeaveRepository();
