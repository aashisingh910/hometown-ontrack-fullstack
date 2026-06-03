import { Router } from 'express';
import { getLeaves, getLeaveSummary, getLeave, approveLeave, rejectLeave } from './leave.controller';

const router = Router();

router.get('/', getLeaves);
router.get('/summary', getLeaveSummary);
router.get('/:id', getLeave);
router.put('/:id/approve', approveLeave);
router.put('/:id/reject', rejectLeave);

export default router;
