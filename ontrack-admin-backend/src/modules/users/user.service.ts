import { userRepository } from './user.repository';
import { normaliseUserBody } from './user.validation';
import { hashPassword } from '../../common/utils/password';
import { generateEmployeeCode } from '../../common/utils/generate-id';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { Request } from 'express';
import { Role } from '../../common/constants/roles';

export class UserService {
  private buildFilter(req: Request, roleOverride?: string) {
    const filter: Record<string, unknown> = {};
    const { search, status, storeId, region } = req.query;

    if (roleOverride) filter.role = roleOverride;
    else if (req.query.role) filter.role = req.query.role;

    if (status) filter.status = status;
    if (storeId) filter.storeId = storeId;
    if (region) filter.region = region;

    if (search) {
      filter.$or = [
        { fullName: { $regex: search, $options: 'i' } },
        { email: { $regex: search, $options: 'i' } },
        { employeeCode: { $regex: search, $options: 'i' } },
        { mobile: { $regex: search, $options: 'i' } },
      ];
    }
    return filter;
  }

  async getAll(req: Request, roleOverride?: string) {
    const { page, limit, skip } = getPaginationOptions(req);
    const filter = this.buildFilter(req, roleOverride);
    const { data, total } = await userRepository.findAll(filter, skip, limit);
    return buildPaginatedResult(data, total, { page, limit, skip });
  }

  async getById(id: string) {
    const user = await userRepository.findById(id);
    if (!user) throw new Error('User not found');
    return user;
  }

  async create(data: Record<string, unknown>, role?: Role) {
    const normalised = normaliseUserBody(data);
    const existing = await userRepository.findByEmail(normalised.email as string);
    if (existing) throw new Error('Email already in use');

    const hashedPassword = await hashPassword(normalised.password as string);
    const employeeCode = normalised.employeeCode || generateEmployeeCode();

    return userRepository.create({
      ...normalised,
      password: hashedPassword,
      employeeCode,
      role: role || (normalised.role as Role) || Role.STAFF,
    } as any);
  }

  async update(id: string, data: Record<string, unknown>) {
    const normalised = normaliseUserBody(data);
    const user = await userRepository.update(id, normalised as any);
    if (!user) throw new Error('User not found');
    return user;
  }

  async delete(id: string) {
    const user = await userRepository.delete(id);
    if (!user) throw new Error('User not found');
    return user;
  }

  async assignStore(id: string, storeId: string) {
    return userRepository.update(id, { storeId } as any);
  }

  async assignManager(id: string, managerId: string) {
    return userRepository.update(id, { managerId } as any);
  }

  async bulkImport(users: Record<string, unknown>[]) {
    const results = { success: 0, failed: 0, errors: [] as string[] };
    for (const userData of users) {
      try {
        await this.create(userData);
        results.success++;
      } catch (err: any) {
        results.failed++;
        results.errors.push(err.message);
      }
    }
    return results;
  }
}

export const userService = new UserService();
