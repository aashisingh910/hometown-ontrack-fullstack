import { leaveRepository } from './leave.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import { LeaveStatus } from '../../common/constants/status';

export class LeaveService {
  private buildFilter(req: Request) {
    const filter: Record<string, unknown> = {};
    const { status, storeId, dateFrom, dateTo } = req.query;
    if (status) filter.status = status;
    if (storeId) filter.storeId = storeId;
    if (dateFrom || dateTo) {
      const dateFilter: Record<string, Date> = {};
      if (dateFrom) dateFilter.$gte = new Date(dateFrom as string);
      if (dateTo) dateFilter.$lte = new Date(dateTo as string);
      filter.startDate = dateFilter;
    }
    return filter;
  }

  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter = this.buildFilter(req);
    const { data, total } = await leaveRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getSummary(req: Request) {
    const filter = this.buildFilter(req);
    const counts = await leaveRepository.countByStatus(filter);
    const summary: Record<string, number> = {};
    counts.forEach((c: { _id: string; count: number }) => { summary[c._id] = c.count; });
    return summary;
  }

  async getById(id: string) {
    const leave = await leaveRepository.findById(id);
    if (!leave) throw new Error('Leave not found');
    return leave;
  }

  async approve(id: string, adminId: string, remarks?: string) {
    const leave = await leaveRepository.findById(id);
    if (!leave) throw new Error('Leave not found');
    if (leave.status !== LeaveStatus.PENDING) throw new Error('Leave is not pending');
    return leaveRepository.update(id, {
      status: LeaveStatus.APPROVED,
      approvedBy: adminId as any,
      remarks,
    });
  }

  async reject(id: string, adminId: string, remarks?: string) {
    const leave = await leaveRepository.findById(id);
    if (!leave) throw new Error('Leave not found');
    if (leave.status !== LeaveStatus.PENDING) throw new Error('Leave is not pending');
    return leaveRepository.update(id, {
      status: LeaveStatus.REJECTED,
      approvedBy: adminId as any,
      remarks,
    });
  }
}

export const leaveService = new LeaveService();
