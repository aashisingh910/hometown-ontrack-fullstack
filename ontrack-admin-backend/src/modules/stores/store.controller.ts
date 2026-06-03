import { Request, Response } from 'express';
import { storeService } from './store.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getStores = asyncHandler(async (req: Request, res: Response) => {
  const result = await storeService.getAll(req);
  return successResponse(res, 'Stores fetched successfully', result);
});

export const getStore = asyncHandler(async (req: Request, res: Response) => {
  const store = await storeService.getById(String(req.params.id));
  return successResponse(res, 'Store fetched successfully', store);
});

export const createStore = asyncHandler(async (req: Request, res: Response) => {
  const store = await storeService.create(req.body);
  await createAuditLog(req, 'CREATE_STORE', 'STORES', store._id.toString(), null, req.body);
  return successResponse(res, 'Store created successfully', store, 201);
});

export const updateStore = asyncHandler(async (req: Request, res: Response) => {
  const store = await storeService.update(String(req.params.id), req.body);
  await createAuditLog(req, 'UPDATE_STORE', 'STORES', String(req.params.id), null, req.body);
  return successResponse(res, 'Store updated successfully', store);
});

export const deleteStore = asyncHandler(async (req: Request, res: Response) => {
  await storeService.delete(String(req.params.id));
  await createAuditLog(req, 'DELETE_STORE', 'STORES', String(req.params.id));
  return successResponse(res, 'Store deleted successfully');
});

export const getStoreHealth = asyncHandler(async (req: Request, res: Response) => {
  const health = await storeService.getStoreHealth(String(req.params.id));
  return successResponse(res, 'Store health fetched successfully', health);
});
