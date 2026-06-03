import { Request, Response } from 'express';
import { regionService } from './region.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getRegions = asyncHandler(async (req: Request, res: Response) => {
  const result = await regionService.getAll(req);
  return successResponse(res, 'Regions fetched successfully', result);
});

export const getRegion = asyncHandler(async (req: Request, res: Response) => {
  const region = await regionService.getById(String(req.params.id));
  return successResponse(res, 'Region fetched successfully', region);
});

export const createRegion = asyncHandler(async (req: Request, res: Response) => {
  const region = await regionService.create(req.body);
  return successResponse(res, 'Region created successfully', region, 201);
});

export const updateRegion = asyncHandler(async (req: Request, res: Response) => {
  const region = await regionService.update(String(req.params.id), req.body);
  return successResponse(res, 'Region updated successfully', region);
});

export const deleteRegion = asyncHandler(async (req: Request, res: Response) => {
  await regionService.delete(String(req.params.id));
  return successResponse(res, 'Region deleted successfully');
});

export const getRegionPerformance = asyncHandler(async (req: Request, res: Response) => {
  const perf = await regionService.getPerformance(String(req.params.id));
  return successResponse(res, 'Region performance fetched successfully', perf);
});
