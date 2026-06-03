import { auditLogRepository } from './audit-log.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';

export class AuditLogService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { module, action, actorUserId, dateFrom, dateTo } = req.query;
    if (module) filter.module = module;
    if (action) filter.action = action;
    if (actorUserId) filter.actorUserId = actorUserId;
    if (dateFrom || dateTo) {
      const dateFilter: Record<string, Date> = {};
      if (dateFrom) dateFilter.$gte = new Date(dateFrom as string);
      if (dateTo) dateFilter.$lte = new Date(dateTo as string);
      filter.timestamp = dateFilter;
    }
    const { data, total } = await auditLogRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const log = await auditLogRepository.findById(id);
    if (!log) throw new Error('Audit log not found');
    return log;
  }
}
export const auditLogService = new AuditLogService();
