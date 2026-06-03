import { Router } from 'express';
import { getRewards, getReward, createReward, updateReward, deleteReward, assignReward } from './reward.controller';

const router = Router();
router.get('/', getRewards);
router.get('/:id', getReward);
router.post('/', createReward);
router.put('/:id', updateReward);
router.delete('/:id', deleteReward);
router.post('/assign', assignReward);
export default router;
