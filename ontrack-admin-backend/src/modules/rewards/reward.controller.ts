import { Request, Response } from 'express';
import { rewardService } from './reward.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getRewards = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Rewards fetched', await rewardService.getAll(req));
});
export const getReward = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Reward fetched', await rewardService.getById(String(req.params.id)));
});
export const createReward = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Reward created', await rewardService.create({ ...req.body, issuedBy: req.user!.userId }), 201);
});
export const updateReward = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Reward updated', await rewardService.update(String(req.params.id), req.body));
});
export const deleteReward = asyncHandler(async (req: Request, res: Response) => {
  await rewardService.delete(String(req.params.id));
  return successResponse(res, 'Reward deleted');
});
export const assignReward = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Reward assigned', await rewardService.assign({ ...req.body, issuedBy: req.user!.userId }), 201);
});
