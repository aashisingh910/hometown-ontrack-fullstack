
import { AssignmentModel, AssignmentSubmissionModel, IAssignment, IAssignmentSubmission } from './assignment.model';


export class AssignmentRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      AssignmentModel.find(filter).populate('createdBy', 'fullName').skip(skip).limit(limit).sort({ createdAt: -1 }),
      AssignmentModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return AssignmentModel.findById(id); }
  async create(data: Partial<IAssignment>) { return AssignmentModel.create(data); }
  async update(id: string, data: Partial<IAssignment>) { return AssignmentModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return AssignmentModel.findByIdAndDelete(id); }

  async findSubmissions(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      AssignmentSubmissionModel.find(filter)
        .populate('userId', 'fullName employeeCode')
        .populate('assignmentId', 'title')
        .populate('reviewedBy', 'fullName')
        .skip(skip).limit(limit).sort({ submittedAt: -1 }),
      AssignmentSubmissionModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findSubmissionById(id: string) { return AssignmentSubmissionModel.findById(id); }
  async updateSubmission(id: string, data: Partial<IAssignmentSubmission>) { return AssignmentSubmissionModel.findByIdAndUpdate(id, data, { new: true }); }
}

export const assignmentRepository = new AssignmentRepository();
