
import { CertificateModel, ICertificate } from './certificate.model';


export class CertificateRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      CertificateModel.find(filter).populate('userId','fullName employeeCode').populate('courseId','title').skip(skip).limit(limit).sort({ issueDate: -1 }),
      CertificateModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return CertificateModel.findById(id).populate('userId','fullName').populate('courseId','title'); }
  async create(data: Partial<ICertificate>) { return CertificateModel.create(data); }
}
export const certificateRepository = new CertificateRepository();
