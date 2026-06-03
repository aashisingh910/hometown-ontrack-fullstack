import { UserModel } from '../modules/users/user.model';
import { StoreModel } from '../modules/stores/store.model';
import { hashPassword } from '../common/utils/password';
import { Role } from '../common/constants/roles';

const DESIGNATIONS_MGR = ['Store Manager', 'Senior Manager', 'Area Manager'];
const DESIGNATIONS_STAFF = ['Sales Associate', 'Senior Sales Associate', 'Floor Executive', 'Cashier', 'Visual Merchandiser', 'Customer Service Executive'];
const DEPARTMENTS = ['Sales', 'Operations', 'Customer Service', 'Visual Merchandising', 'Accounts'];
const FIRST_NAMES = ['Aarav', 'Priya', 'Rahul', 'Sneha', 'Kiran', 'Pooja', 'Amit', 'Neha', 'Suresh', 'Anita', 'Vijay', 'Meera', 'Rajesh', 'Sunita', 'Deepak', 'Kavya', 'Mohan', 'Lakshmi', 'Arjun', 'Divya'];
const LAST_NAMES = ['Sharma', 'Patel', 'Singh', 'Kumar', 'Joshi', 'Gupta', 'Verma', 'Nair', 'Reddy', 'Mehta', 'Shah', 'Rao', 'Iyer', 'Pillai', 'Chatterjee', 'Das', 'Tiwari', 'Mishra', 'Pandey', 'Yadav'];

const randomFrom = <T>(arr: T[]): T => arr[Math.floor(Math.random() * arr.length)];

export const seedUsers = async (): Promise<void> => {
  const managerCount = await UserModel.countDocuments({ role: Role.MANAGER });
  const staffCount = await UserModel.countDocuments({ role: Role.STAFF });

  if (managerCount >= 44 && staffCount >= 300) {
    console.log('  ✓ Users already seeded');
    return;
  }

  const stores = await StoreModel.find({ status: 'ACTIVE' } as any);
  if (!stores.length) throw new Error('Seed stores first');

  const hashedPassword = await hashPassword('Manager@123');
  const staffHashedPassword = await hashPassword('Staff@123');

  // Create 44 managers (one per store)
  if (managerCount < 44) {
    const managers = stores.map((store, i) => {
      const firstName = randomFrom(FIRST_NAMES);
      const lastName = randomFrom(LAST_NAMES);
      return {
        fullName: `${firstName} ${lastName}`,
        email: `manager.${store.storeCode.toLowerCase()}@hometown.com`,
        mobile: `98${String(10000000 + i).slice(1)}`,
        password: hashedPassword,
        role: Role.MANAGER,
        designation: randomFrom(DESIGNATIONS_MGR),
        department: 'Operations',
        employeeCode: `MGR${String(i + 1).padStart(3, '0')}`,
        storeId: store._id,
        joiningDate: new Date(2021, Math.floor(Math.random() * 12), Math.floor(Math.random() * 28) + 1),
        status: 'ACTIVE',
      };
    });
    const createdManagers = await UserModel.insertMany(managers);

    // Link managers to stores
    await Promise.all(createdManagers.map((mgr, i) =>
      StoreModel.findByIdAndUpdate(stores[i]._id, { managerId: mgr._id })
    ));
    console.log(`  ✓ 44 managers created`);
  }

  // Create 300 staff
  if (staffCount < 300) {
    const staffList = [];
    for (let i = 0; i < 300; i++) {
      const store = stores[i % stores.length];
      const firstName = randomFrom(FIRST_NAMES);
      const lastName = randomFrom(LAST_NAMES);
      staffList.push({
        fullName: `${firstName} ${lastName}`,
        email: `staff${i + 1}@hometown.com`,
        mobile: `97${String(10000000 + i).slice(1)}`,
        password: staffHashedPassword,
        role: Role.STAFF,
        designation: randomFrom(DESIGNATIONS_STAFF),
        department: randomFrom(DEPARTMENTS),
        employeeCode: `EMP${String(i + 1).padStart(4, '0')}`,
        storeId: store._id,
        joiningDate: new Date(2022, Math.floor(Math.random() * 12), Math.floor(Math.random() * 28) + 1),
        status: Math.random() > 0.05 ? 'ACTIVE' : 'INACTIVE',
      });
    }
    await UserModel.insertMany(staffList);
    console.log(`  ✓ 300 staff members created`);
  }
};
