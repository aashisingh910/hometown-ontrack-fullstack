
import { StoreModel, IStore } from './store.model';


export class StoreRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      StoreModel.find(filter).populate('managerId', 'fullName email').skip(skip).limit(limit).sort({ createdAt: -1 }),
      StoreModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return StoreModel.findById(id).populate('managerId', 'fullName email mobile');
  }

  async create(data: Partial<IStore>) {
    return StoreModel.create(data);
  }

  async update(id: string, data: Partial<IStore>) {
    return StoreModel.findByIdAndUpdate(id, data, { new: true, runValidators: true });
  }

  async delete(id: string) {
    return StoreModel.findByIdAndDelete(id);
  }

  async count(filter: any = {}) {
    return StoreModel.countDocuments(filter);
  }
}

export const storeRepository = new StoreRepository();
