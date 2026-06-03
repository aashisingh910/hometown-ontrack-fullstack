import { documentRepository } from './document.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import { DocumentStatus } from '../../common/constants/status';

export class DocumentService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { status, search } = req.query;
    if (status) filter.status = status;
    if (search) filter.documentType = { $regex: search, $options: 'i' };
    const { data, total } = await documentRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getPending(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const { data, total } = await documentRepository.findAll({ status: DocumentStatus.PENDING }, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const d = await documentRepository.findById(id);
    if (!d) throw new Error('Document not found');
    return d;
  }
  async approve(id: string, adminId: string, remarks?: string) {
    const d = await documentRepository.findById(id);
    if (!d) throw new Error('Document not found');
    return documentRepository.update(id, { status: DocumentStatus.APPROVED, reviewedBy: adminId as any, reviewRemarks: remarks });
  }
  async reject(id: string, adminId: string, remarks?: string) {
    const d = await documentRepository.findById(id);
    if (!d) throw new Error('Document not found');
    return documentRepository.update(id, { status: DocumentStatus.REJECTED, reviewedBy: adminId as any, reviewRemarks: remarks });
  }
}
export const documentService = new DocumentService();
