
import { AttendanceModel, IAttendance } from './attendance.model';


export class AttendanceRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      AttendanceModel.find(filter)
        .populate('userId', 'fullName employeeCode')
        .populate('storeId', 'storeName storeCode')
        .skip(skip).limit(limit).sort({ date: -1 }),
      AttendanceModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return AttendanceModel.findById(id)
      .populate('userId', 'fullName employeeCode')
      .populate('storeId', 'storeName storeCode');
  }

  async update(id: string, data: Partial<IAttendance>) {
    return AttendanceModel.findByIdAndUpdate(id, data, { new: true });
  }

  async countByStatus(filter: any) {
    return AttendanceModel.aggregate([
      { $match: filter },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]);
  }

  async countDocuments(filter: any) {
    return AttendanceModel.countDocuments(filter);
  }
}

export const attendanceRepository = new AttendanceRepository();
