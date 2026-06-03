import { Request, Response } from 'express';
import { announcementService } from './announcement.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getAnnouncements = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Announcements fetched', await announcementService.getAll(req));
});
export const getAnnouncement = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Announcement fetched', await announcementService.getById(String(req.params.id)));
});
export const createAnnouncement = asyncHandler(async (req: Request, res: Response) => {
  const a = await announcementService.create(req.body, req.user!.userId);
  await createAuditLog(req, 'CREATE_ANNOUNCEMENT', 'ANNOUNCEMENTS', a._id.toString());
  return successResponse(res, 'Announcement created', a, 201);
});
export const updateAnnouncement = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Announcement updated', await announcementService.update(String(req.params.id), req.body));
});
export const deleteAnnouncement = asyncHandler(async (req: Request, res: Response) => {
  await announcementService.delete(String(req.params.id));
  return successResponse(res, 'Announcement deleted');
});
export const getReadStatus = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Read status fetched', await announcementService.getReadStatus(String(req.params.id)));
});
