import { Request, Response } from 'express';
import { reportService } from './report.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

const extractFilter = (req: Request) => ({
  dateFrom: req.query.dateFrom as string,
  dateTo: req.query.dateTo as string,
  storeId: req.query.storeId as string,
  region: req.query.region as string,
  role: req.query.role as string,
  status: req.query.status as string,
});

export const getAttendanceReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Attendance report fetched', await reportService.getAttendanceReport(extractFilter(req)));
});
export const getStorePerformanceReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Store performance report fetched', await reportService.getStorePerformanceReport(extractFilter(req)));
});
export const getStaffPerformanceReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Staff performance report fetched', await reportService.getStaffPerformanceReport(extractFilter(req)));
});
export const getLearningReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Learning report fetched', await reportService.getLearningReport(extractFilter(req)));
});
export const getTargetsReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Targets report fetched', await reportService.getTargetsReport(extractFilter(req)));
});
export const getTicketsReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Tickets report fetched', await reportService.getTicketsReport(extractFilter(req)));
});
export const getChecklistsReport = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Checklists report fetched', await reportService.getChecklistsReport(extractFilter(req)));
});
export const exportReport = asyncHandler(async (req: Request, res: Response) => {
  const { exportType = 'JSON' } = req.query;
  return successResponse(res, `Export (${exportType}) ready`, { message: 'Integrate json2csv or exceljs for CSV/Excel/PDF export', exportType });
});
