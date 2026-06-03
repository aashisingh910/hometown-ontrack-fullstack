import { UserModel } from '../modules/users/user.model';
import { hashPassword } from '../common/utils/password';
import { Role } from '../common/constants/roles';
import { UserStatus } from '../common/constants/status';
import { ADMIN_PERMISSIONS } from '../common/constants/permissions';

export const seedAdmin = async (): Promise<void> => {
  const existing = await UserModel.findOne({ email: 'admin@hometown.com' });
  if (existing) { console.log('  ✓ Admin already exists'); return; }
  const hashedPassword = await hashPassword('admin@123');
  await UserModel.create({
    fullName: 'Super Admin',
    email: 'admin@hometown.com',
    mobile: '9999999999',
    password: hashedPassword,
    role: Role.ADMIN,
    designation: 'System Administrator',
    department: 'IT',
    employeeCode: 'ADM001',
    joiningDate: new Date('2020-01-01'),
    status: UserStatus.ACTIVE,
    permissions: ADMIN_PERMISSIONS,
  });
  console.log('  ✓ Admin created: admin@hometown.com / admin@123');
};
