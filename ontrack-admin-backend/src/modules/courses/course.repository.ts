
import { CourseModel, ICourse } from './course.model';


export class CourseRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      CourseModel.find(filter).populate('createdBy', 'fullName').skip(skip).limit(limit).sort({ createdAt: -1 }),
      CourseModel.countDocuments(filter),
    ]);
    return { data, total };
  }
  async findById(id: string) { return CourseModel.findById(id).populate('createdBy', 'fullName'); }
  async create(data: Partial<ICourse>) { return CourseModel.create(data); }
  async update(id: string, data: Partial<ICourse>) { return CourseModel.findByIdAndUpdate(id, data, { new: true }); }
  async delete(id: string) { return CourseModel.findByIdAndDelete(id); }
}

export const courseRepository = new CourseRepository();
