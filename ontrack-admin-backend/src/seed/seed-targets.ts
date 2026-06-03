import { TargetModel } from '../modules/targets/target.model';
import { StoreModel } from '../modules/stores/store.model';
import { UserModel } from '../modules/users/user.model';
import { Role } from '../common/constants/roles';

const TARGET_TYPES = ['SALES', 'CONVERSION', 'LEARNING', 'ATTENDANCE', 'CUSTOMER_FOLLOWUP'];

export const seedTargets = async (): Promise<void> => {
  const count = await TargetModel.countDocuments();
  if (count > 100) { console.log('  ✓ Targets already seeded'); return; }

  const admin = await UserModel.findOne({ role: Role.ADMIN } as any);
  const stores = await StoreModel.find({ status: 'ACTIVE' } as any).limit(10);
  if (!admin || !stores.length) throw new Error('Seed admin and stores first');

  const today = new Date();
  const months = [];
  for (let i = 2; i >= 0; i--) {
    const d = new Date(today);
    d.setMonth(d.getMonth() - i);
    months.push(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`);
  }

  const targets = [];
  for (const store of stores) {
    for (const month of months) {
      for (const type of TARGET_TYPES) {
        const targetValue = type === 'SALES' ? 500000 + Math.floor(Math.random() * 500000) : 100;
        const achievedValue = Math.floor(targetValue * (0.6 + Math.random() * 0.5));
        const percentage = Math.min(100, Math.round((achievedValue / targetValue) * 100));
        targets.push({
          title: `${type} Target - ${store.storeName} ${month}`,
          targetType: type,
          storeId: store._id,
          region: store.region,
          month,
          targetValue,
          achievedValue,
          percentage,
          status: percentage >= 100 ? 'COMPLETED' : percentage < 60 ? 'MISSED' : 'ACTIVE',
          createdBy: admin._id,
        });
      }
    }
  }

  await TargetModel.insertMany(targets);
  console.log(`  ✓ ${targets.length} target records created`);
};
