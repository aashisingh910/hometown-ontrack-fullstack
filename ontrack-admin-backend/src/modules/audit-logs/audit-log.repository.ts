import { AuditLogModel, IAuditLog } from './audit-log.model';


export class AuditLogRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      AuditLogModel.find(filter).populate('actorUserId','fullName email').skip(skip).limit(limit).sort({ timestamp: -1 }),
      AuditLogModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return AuditLogModel.findById(id); }
}
export const auditLogRepository = new AuditLogRepository();
