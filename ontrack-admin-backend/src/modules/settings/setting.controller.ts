import { Request, Response } from 'express';
import { settingService } from './setting.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getSettings = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Settings fetched', await settingService.get());
});
export const updateSettings = asyncHandler(async (req: Request, res: Response) => {
  const settings = await settingService.update(req.body);
  await createAuditLog(req, 'UPDATE_SETTINGS', 'SETTINGS', undefined, undefined, req.body);
  return successResponse(res, 'Settings updated', settings);
});
