import { certificateRepository } from './certificate.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import crypto from 'crypto';

export class CertificateService {
  async getAll(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter: Record<string, unknown> = {};
    const { userId, courseId } = req.query;
    if (userId) filter.userId = userId;
    if (courseId) filter.courseId = courseId;
    const { data, total } = await certificateRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }
  async getById(id: string) {
    const c = await certificateRepository.findById(id);
    if (!c) throw new Error('Certificate not found');
    return c;
  }
  async generate(data: { userId: string; courseId?: string; certificateTitle: string }) {
    const qrCode = crypto.randomBytes(16).toString('hex');
    const certUrl = `https://ontrack.hometown.com/certs/${qrCode}`;
    return certificateRepository.create({ ...data, qrCode, certificateUrl: certUrl, issueDate: new Date() } as any);
  }
}
export const certificateService = new CertificateService();
