
import { RegionModel, IRegion } from './region.model';


export class RegionRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      RegionModel.find(filter).skip(skip).limit(limit).sort({ createdAt: -1 }),
      RegionModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return RegionModel.findById(id);
  }

  async create(data: Partial<IRegion>) {
    return RegionModel.create(data);
  }

  async update(id: string, data: Partial<IRegion>) {
    return RegionModel.findByIdAndUpdate(id, data, { new: true, runValidators: true });
  }

  async delete(id: string) {
    return RegionModel.findByIdAndDelete(id);
  }

  async findAll_noPagination() {
    return RegionModel.find({ status: 'ACTIVE' });
  }
}

export const regionRepository = new RegionRepository();
