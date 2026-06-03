
import { UserModel, IUser } from './user.model';


export class UserRepository {
  async findAll(filter: any, skip: number, limit: number) {
    const [data, total] = await Promise.all([
      UserModel.find(filter)
        .select('-password')
        .populate('storeId', 'storeName storeCode city')
        .populate('managerId', 'fullName email')
        .skip(skip)
        .limit(limit)
        .sort({ createdAt: -1 }),
      UserModel.countDocuments(filter),
    ]);
    return { data, total };
  }

  async findById(id: string) {
    return UserModel.findById(id)
      .select('-password')
      .populate('storeId', 'storeName storeCode city')
      .populate('managerId', 'fullName email');
  }

  async findByEmail(email: string) {
    return UserModel.findOne({ email: email.toLowerCase() });
  }

  async create(data: Partial<IUser>) {
    return UserModel.create(data);
  }

  async update(id: string, data: Partial<IUser>) {
    return UserModel.findByIdAndUpdate(id, data, { new: true, runValidators: true }).select('-password');
  }

  async delete(id: string) {
    return UserModel.findByIdAndDelete(id);
  }

  async count(filter: any = {}) {
    return UserModel.countDocuments(filter);
  }
}

export const userRepository = new UserRepository();
