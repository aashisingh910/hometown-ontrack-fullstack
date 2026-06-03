import { Request, Response, NextFunction } from 'express';
import { AuditLogModel } from '../../modules/audit-logs/audit-log.model';

export const createAuditLog = async (
  req: Request,
  action: string,
  module: string,
  targetId?: string,
  oldValue?: unknown,
  newValue?: unknown
): Promise<void> => {
  try {
    if (!req.user) return;
    await AuditLogModel.create({
      actorUserId: req.user.userId,
      actorRole: req.user.role,
      action,
      module,
      targetId,
      oldValue,
      newValue,
      ipAddress: req.ip || req.socket.remoteAddress,
      userAgent: req.headers['user-agent'],
      timestamp: new Date(),
    });
  } catch (err) {
    console.error('Audit log error:', err);
  }
};

export const auditMiddleware =
  (action: string, module: string) =>
  (req: Request, res: Response, next: NextFunction): void => {
    res.on('finish', () => {
      if (res.statusCode < 400) {
        createAuditLog(req, action, module, String(req.params.id || "")).catch(console.error);
      }
    });
    next();
  };
