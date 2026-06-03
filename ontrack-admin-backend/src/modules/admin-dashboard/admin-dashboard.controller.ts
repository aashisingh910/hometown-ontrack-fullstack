import { Request, Response } from 'express';
import { adminDashboardService } from './admin-dashboard.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getKPIs = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Dashboard KPIs fetched', await adminDashboardService.getKPIs());
});
export const getSalesTrend = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Sales trend fetched', await adminDashboardService.getSalesTrend());
});
export const getAttendanceTrend = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Attendance trend fetched', await adminDashboardService.getAttendanceTrend());
});
export const getRegionPerformance = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Region performance fetched', await adminDashboardService.getRegionPerformance());
});
export const getStorePerformance = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Store performance fetched', await adminDashboardService.getStorePerformance());
});
export const getLearningSummary = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Learning summary fetched', await adminDashboardService.getLearningSummary());
});
export const getTicketSummary = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Ticket summary fetched', await adminDashboardService.getTicketSummary());
});
export const getAlertsSummary = asyncHandler(async (_req: Request, res: Response) => {
  return successResponse(res, 'Alerts summary fetched', await adminDashboardService.getAlertsSummary());
});
