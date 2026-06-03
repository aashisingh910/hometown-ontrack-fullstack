/**
 * fix-team-mappings.ts
 *
 * One-time data correction script.
 * Finds all staff/managers with missing or inconsistent mapping records
 * and creates the missing entries so the Teams page works correctly.
 *
 * Run: npx ts-node src/scripts/fix-team-mappings.ts
 */

import 'dotenv/config';
import mongoose from 'mongoose';
import { env } from '../config/env';

import { UserModel } from '../modules/users/user.model';
import { StoreModel } from '../modules/stores/store.model';
import { ManagerStoreMappingModel } from '../modules/teams/models/manager-store-mapping.model';
import { EmployeeStoreMappingModel } from '../modules/teams/models/employee-store-mapping.model';
import { StaffManagerStoreMappingModel } from '../modules/teams/models/staff-manager-store-mapping.model';
import { Role } from '../common/constants/roles';

async function run() {
  console.log('\n🔧 Fix Team Mappings Script');
  console.log('============================');
  await mongoose.connect(env.MONGO_URI);
  console.log('✅ Connected to MongoDB\n');

  let fixed = 0;
  let skipped = 0;
  const issues: string[] = [];

  // ── 1. Manager → store mappings ──────────────────────────────────────────
  console.log('Step 1: Checking manager → store mappings...');
  const managers = await UserModel.find({ role: Role.MANAGER, status: 'ACTIVE' as any, storeId: { $exists: true, $ne: null } } as any).lean();

  for (const mgr of managers) {
    const existing = await ManagerStoreMappingModel.findOne({
      managerId: mgr._id, storeId: mgr.storeId, status: 'ACTIVE' as any,
    });
    if (!existing) {
      await ManagerStoreMappingModel.findOneAndUpdate(
        { managerId: mgr._id, storeId: mgr.storeId },
        { $set: { status: 'ACTIVE' as any, assignedFrom: mgr.createdAt || new Date() } },
        { upsert: true }
      );
      await StoreModel.findByIdAndUpdate(mgr.storeId, { managerId: mgr._id });
      console.log(`  ✓ Created manager-store mapping: ${mgr.fullName} → store ${String(mgr.storeId)}`);
      fixed++;
    } else {
      skipped++;
    }
  }

  // ── 2. Staff → store (employee_store_mappings) ───────────────────────────
  console.log('\nStep 2: Checking staff → store mappings (employee_store_mappings)...');
  const staff = await UserModel.find({ role: Role.STAFF, storeId: { $exists: true, $ne: null } } as any).lean();

  for (const emp of staff) {
    const existing = await EmployeeStoreMappingModel.findOne({
      employeeId: emp._id, storeId: emp.storeId, status: 'ACTIVE' as any,
    });
    if (!existing) {
      await EmployeeStoreMappingModel.findOneAndUpdate(
        { employeeId: emp._id, storeId: emp.storeId },
        { $set: { status: 'ACTIVE' as any, assignedFrom: emp.createdAt || new Date() } },
        { upsert: true }
      );
      fixed++;
    } else {
      skipped++;
    }
  }
  console.log(`  ✓ Processed ${staff.length} staff`);

  // ── 2.5. Auto-assign manager to staff from their store ───────────────────
  console.log('\nStep 2.5: Auto-assigning managers to staff via store manager...');
  const staffNoManager = await UserModel.find({
    role: Role.STAFF,
    storeId: { $exists: true, $ne: null },
    $or: [{ managerId: null }, { managerId: { $exists: false } }],
  } as any).lean();

  const storeManagerCache = new Map<string, string | null>();
  let autoAssigned = 0;

  for (const emp of staffNoManager) {
    const storeKey = String(emp.storeId);
    if (!storeManagerCache.has(storeKey)) {
      const store = await StoreModel.findById(emp.storeId).select('managerId').lean();
      storeManagerCache.set(storeKey, store?.managerId ? String(store.managerId) : null);
    }
    const managerId = storeManagerCache.get(storeKey);
    if (managerId) {
      await UserModel.findByIdAndUpdate(emp._id, { managerId });
      autoAssigned++;
    }
  }
  console.log(`  ✓ Auto-assigned managers to ${autoAssigned} staff`);

  // ── 3. Staff → manager → store (staff_manager_store_mappings) ────────────
  console.log('\nStep 3: Checking staff-manager-store mappings...');
  const staffWithBoth = await UserModel.find({
    role: Role.STAFF,
    storeId:   { $exists: true, $ne: null },
    managerId: { $exists: true, $ne: null },
  } as any).lean();

  for (const emp of staffWithBoth) {
    const existing = await StaffManagerStoreMappingModel.findOne({
      staffId: emp._id, managerId: emp.managerId, storeId: emp.storeId, status: 'ACTIVE' as any,
    });
    if (!existing) {
      await StaffManagerStoreMappingModel.findOneAndUpdate(
        { staffId: emp._id, managerId: emp.managerId, storeId: emp.storeId },
        { $set: { status: 'ACTIVE' as any, assignedFrom: emp.createdAt || new Date() } },
        { upsert: true }
      );
      fixed++;
    } else {
      skipped++;
    }
  }
  console.log(`  ✓ Processed ${staffWithBoth.length} staff with manager+store`);

  // ── 4. Unmapped staff report ──────────────────────────────────────────────
  console.log('\nStep 4: Generating unmapped staff report...');
  const allStaff = await UserModel.find({ role: Role.STAFF } as any).lean();
  const noStore   = allStaff.filter((u) => !u.storeId);
  const noManager = allStaff.filter((u) => !u.managerId);
  const noBoth    = allStaff.filter((u) => !u.storeId && !u.managerId);

  if (noStore.length > 0) {
    issues.push(`${noStore.length} staff with no store`);
    noStore.slice(0, 10).forEach((u) =>
      console.log(`  ⚠  No store: ${u.fullName} (${u.employeeCode || u.email})`)
    );
    if (noStore.length > 10) console.log(`  ... and ${noStore.length - 10} more`);
  }
  if (noManager.length > 0) {
    issues.push(`${noManager.length} staff with no manager`);
    noManager.slice(0, 10).forEach((u) =>
      console.log(`  ⚠  No manager: ${u.fullName} (${u.employeeCode || u.email})`)
    );
    if (noManager.length > 10) console.log(`  ... and ${noManager.length - 10} more`);
  }

  // ── Summary ───────────────────────────────────────────────────────────────
  console.log('\n============================');
  console.log('Summary:');
  console.log(`  Fixed:   ${fixed}`);
  console.log(`  Skipped: ${skipped} (already correct)`);
  console.log(`  Total staff:       ${allStaff.length}`);
  console.log(`  Without store:     ${noStore.length}`);
  console.log(`  Without manager:   ${noManager.length}`);
  console.log(`  Without both:      ${noBoth.length}`);
  if (issues.length > 0) {
    console.log('\n⚠  Issues remaining (need manual assignment):');
    issues.forEach((i) => console.log(`  - ${i}`));
  } else {
    console.log('\n✅ All mappings are correct!');
  }

  await mongoose.disconnect();
  console.log('\n📴 Done.\n');
}

run().catch((err) => {
  console.error('❌ Script failed:', err);
  process.exit(1);
});
