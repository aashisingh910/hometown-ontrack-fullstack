import { Request, Response } from 'express';
import { teamsService } from './teams.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

// ── Admin controllers ────────────────────────────────────────────────────────

export const adminGetTeams = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.getAdminTeams(req);
  return successResponse(res, 'Teams fetched successfully', result);
});

export const adminGetTeamByStore = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.getTeamByStore(String(req.params.storeId), req);
  return successResponse(res, 'Team by store fetched successfully', result);
});

export const adminGetTeamByManager = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.getTeamByManager(String(req.params.managerId), req);
  return successResponse(res, 'Team by manager fetched successfully', result);
});

export const adminGetStaffProfile = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.getStaffProfile(String(req.params.staffId));
  return successResponse(res, 'Staff profile fetched successfully', result);
});

export const adminMapStaff = asyncHandler(async (req: Request, res: Response) => {
  const { managerId, storeId, staffId } = req.body;
  const result = await teamsService.mapStaff(managerId, storeId, staffId);
  return successResponse(res, 'Staff mapped successfully', result, 201);
});

export const adminBulkMap = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.bulkMapStaff(req.body.entries || []);
  return successResponse(res, 'Bulk mapping completed', result);
});

export const adminChangeStore = asyncHandler(async (req: Request, res: Response) => {
  const { newStoreId, managerId } = req.body;
  const result = await teamsService.changeStore(String(req.params.staffId), newStoreId, managerId);
  return successResponse(res, 'Staff store changed successfully', result);
});

export const adminChangeManager = asyncHandler(async (req: Request, res: Response) => {
  const { newManagerId } = req.body;
  const result = await teamsService.changeManager(String(req.params.staffId), newManagerId);
  return successResponse(res, 'Staff manager changed successfully', result);
});

export const adminCreateStaff = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.createStaff(req.body, req.user?.userId);
  return successResponse(res, 'Staff created successfully', result, 201);
});

export const adminUpdateStaff = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.updateStaff(String(req.params.staffId), req.body);
  return successResponse(res, 'Staff updated successfully', result);
});

export const adminDeleteStaff = asyncHandler(async (req: Request, res: Response) => {
  const hard = req.query.hard === 'true';
  const result = await teamsService.deleteStaff(String(req.params.staffId), hard);
  return successResponse(res, hard ? 'Staff deleted' : 'Staff deactivated', result);
});

export const adminGetSummary = asyncHandler(async (_req: Request, res: Response) => {
  const result = await teamsService.getSummary();
  return successResponse(res, 'Team summary fetched', result);
});

export const adminGetUnmapped = asyncHandler(async (_req: Request, res: Response) => {
  const result = await teamsService.getUnmappedStaff();
  return successResponse(res, 'Unmapped staff fetched', result);
});

export const adminGetStoreManagerMapping = asyncHandler(async (_req: Request, res: Response) => {
  const result = await teamsService.getStoreManagerMapping();
  return successResponse(res, 'Store-manager mapping fetched', result);
});

export const adminAssignManagerToStore = asyncHandler(async (req: Request, res: Response) => {
  const { managerId, storeId } = req.body;
  if (!managerId || !storeId) {
    return res.status(400).json({ success: false, message: 'managerId and storeId are required' });
  }
  const result = await teamsService.assignManagerToStore(managerId, storeId, req.user?.userId);
  return successResponse(res, 'Manager assigned to store', result);
});

export const adminGetFilters = asyncHandler(async (_req: Request, res: Response) => {
  const result = await teamsService.getFilterOptions();
  return successResponse(res, 'Filter options fetched', result);
});

// ── Manager controllers ──────────────────────────────────────────────────────

export const managerGetTeam = asyncHandler(async (req: Request, res: Response) => {
  // In a real auth flow, managerId comes from req.user._id
  const managerId = (req as any).user?._id || req.query.managerId as string;
  if (!managerId) return res.status(400).json({ success: false, message: 'managerId required' });
  const result = await teamsService.getManagerTeam(String(managerId), req);
  return successResponse(res, 'Team fetched successfully', result);
});

export const managerGetStaffProfile = asyncHandler(async (req: Request, res: Response) => {
  const result = await teamsService.getStaffProfile(String(req.params.staffId));
  return successResponse(res, 'Staff profile fetched successfully', result);
});
