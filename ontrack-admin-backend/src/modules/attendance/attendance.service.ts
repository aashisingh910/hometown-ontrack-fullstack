import { attendanceRepository } from './attendance.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import { AttendanceStatus, CorrectionStatus } from '../../common/constants/status';

export class AttendanceService {
  private buildFilter(req: Request) {
    const filter: Record<string, unknown> = {};
    const { status, storeId, dateFrom, dateTo } = req.query;
    if (status) filter.status = status;
    if (storeId) filter.storeId = storeId;
    if (dateFrom || dateTo) {
      const dateFilter: Record<string, Date> = {};
      if (dateFrom) dateFilter.$gte = new Date(dateFrom as string);
      if (dateTo) dateFilter.$lte = new Date(dateTo as string);
      filter.date = dateFilter;
    }
    return filter;
  }

  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter = this.buildFilter(req);
    const { data, total } = await attendanceRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getSummary(req: Request) {
    const filter = this.buildFilter(req);
    const statusCounts = await attendanceRepository.countByStatus(filter);
    const summary: Record<string, number> = {};
    statusCounts.forEach((s: { _id: string; count: number }) => {
      summary[s._id] = s.count;
    });
    const total = Object.values(summary).reduce((a, b) => a + b, 0);
    return { summary, total };
  }

  async getByStore(storeId: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = { storeId };
    const { date } = req.query;
    if (date) filter.date = new Date(date as string);
    const { data, total } = await attendanceRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getByUser(userId: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = { userId };
    const { data, total } = await attendanceRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getLateAttendance(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = { status: AttendanceStatus.LATE };
    const { storeId, dateFrom, dateTo } = req.query;
    if (storeId) filter.storeId = storeId;
    if (dateFrom || dateTo) {
      const dateFilter: Record<string, Date> = {};
      if (dateFrom) dateFilter.$gte = new Date(dateFrom as string);
      if (dateTo) dateFilter.$lte = new Date(dateTo as string);
      filter.date = dateFilter;
    }
    const { data, total } = await attendanceRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getCorrections(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = { correctionStatus: CorrectionStatus.PENDING };
    const { data, total } = await attendanceRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async approveCorrection(id: string, adminId: string) {
    const record = await attendanceRepository.findById(id);
    if (!record) throw new Error('Attendance record not found');
    return attendanceRepository.update(id, {
      correctionStatus: CorrectionStatus.APPROVED,
      approvedBy: adminId as any,
    });
  }

  async rejectCorrection(id: string, remarks?: string) {
    const record = await attendanceRepository.findById(id);
    if (!record) throw new Error('Attendance record not found');
    return attendanceRepository.update(id, {
      correctionStatus: CorrectionStatus.REJECTED,
      correctionReason: remarks,
    });
  }
}

export const attendanceService = new AttendanceService();
