import { Router } from 'express';
import { getAuditLogs, getAuditLog } from './audit-log.controller';

const router = Router();
router.get('/', getAuditLogs);
router.get('/:id', getAuditLog);
export default router;
