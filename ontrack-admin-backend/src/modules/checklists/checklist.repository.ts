
import { ChecklistModel, ChecklistSubmissionModel, IChecklist, IChecklistSubmission } from './checklist.model';


export class ChecklistRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      ChecklistModel.find(filter).populate('createdBy','fullName').skip(skip).limit(limit).sort({ createdAt: -1 }),
      ChecklistModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return ChecklistModel.findById(id); }
  async create(data: Partial<IChecklist>) { return ChecklistModel.create(data); }
  async update(id: string, data: Partial<IChecklist>) { return ChecklistModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return ChecklistModel.findByIdAndDelete(id); }

  async findSubmissions(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      ChecklistSubmissionModel.find(filter)
        .populate('userId','fullName employeeCode')
        .populate('storeId','storeName')
        .populate('checklistId','title')
        .skip(skip).limit(limit).sort({ submittedAt: -1 }),
      ChecklistSubmissionModel.countDocuments(filter),
    ]);
    return { data, total };
  }
}
export const checklistRepository = new ChecklistRepository();
