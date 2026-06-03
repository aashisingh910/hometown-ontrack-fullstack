import { Request, Response } from 'express';
import { certificateService } from './certificate.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';

export const getCertificates = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Certificates fetched', await certificateService.getAll(req));
});
export const getCertificate = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Certificate fetched', await certificateService.getById(String(req.params.id)));
});
export const generateCertificate = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Certificate generated', await certificateService.generate(req.body), 201);
});
