
import { DocumentModel, IDocument } from './document.model';


export class DocumentRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      DocumentModel.find(filter).populate('userId','fullName employeeCode').populate('reviewedBy','fullName').skip(skip).limit(limit).sort({ uploadedAt: -1 }),
      DocumentModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return DocumentModel.findById(id).populate('userId','fullName email'); }
  async update(id: string, data: Partial<IDocument>) { return DocumentModel.findByIdAndUpdate(id, data, { new: true }); }
}
export const documentRepository = new DocumentRepository();
