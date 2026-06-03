/**
 * import-json-dataset.ts
 *
 * Reads all JSON files from src/data/, converts string IDs to MongoDB ObjectIds,
 * preserves cross-collection relationships, and inserts documents in dependency order.
 *
 * Run:  npx ts-node src/seed/import-json-dataset.ts
 */

import 'dotenv/config';
import path from 'path';
import fs from 'fs';
import mongoose from 'mongoose';
import { env } from '../config/env';
import { hashPassword } from '../common/utils/password';

// Models – existing
import { UserModel } from '../modules/users/user.model';
import { StoreModel } from '../modules/stores/store.model';
import { AttendanceModel } from '../modules/attendance/attendance.model';
import { TargetModel } from '../modules/targets/target.model';
import { TicketModel } from '../modules/tickets/ticket.model';
import { DocumentModel } from '../modules/documents/document.model';
import { RewardModel } from '../modules/rewards/reward.model';
import { AssignmentSubmissionModel } from '../modules/assignments/assignment.model';

// Models – new teams module
import { ManagerStoreMappingModel }      from '../modules/teams/models/manager-store-mapping.model';
import { EmployeeStoreMappingModel }     from '../modules/teams/models/employee-store-mapping.model';
import { StaffManagerStoreMappingModel } from '../modules/teams/models/staff-manager-store-mapping.model';
import { EmployeeProfileModel }          from '../modules/teams/models/employee-profile.model';
import { RoleModel }                     from '../modules/teams/models/role.model';
import { CourseProgressModel }           from '../modules/teams/models/course-progress.model';
import { SkillMatrixModel }              from '../modules/teams/models/skill-matrix.model';
import { JobProfileModel }               from '../modules/teams/models/job-profile.model';
import { MonthlyTargetModel }            from '../modules/teams/models/monthly-target.model';
import { DailySalesModel }               from '../modules/teams/models/daily-sales.model';

// ── Helpers ──────────────────────────────────────────────────────────────────

const DATA_DIR = path.join(__dirname, '../data');

function readJson<T>(filename: string): T[] {
  const filePath = path.join(DATA_DIR, filename);
  if (!fs.existsSync(filePath)) {
    console.warn(`  ⚠  ${filename} not found — skipping`);
    return [];
  }
  return JSON.parse(fs.readFileSync(filePath, 'utf-8')) as T[];
}

/** Central ID map: "json_string_id" → MongoDB ObjectId */
const idMap = new Map<string, mongoose.Types.ObjectId>();

function resolve(jsonId: string | undefined | null): mongoose.Types.ObjectId | undefined {
  if (!jsonId) return undefined;
  const oid = idMap.get(jsonId);
  if (!oid) console.warn(`    ⚠  No ObjectId mapped for: ${jsonId}`);
  return oid;
}

// ── Step 1: Roles ─────────────────────────────────────────────────────────────

async function importRoles() {
  const rows = readJson<any>('roles.json');
  await RoleModel.deleteMany({});
  for (const r of rows) {
    const doc = await RoleModel.create({
      roleName:    r.roleName,
      description: r.description,
      permissions: r.permissions ?? [],
      status:      r.status ?? 'ACTIVE',
    });
    idMap.set(r.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Roles: ${rows.length} inserted`);
}

// ── Step 2: Stores ────────────────────────────────────────────────────────────

async function importStores() {
  const rows = readJson<any>('stores.json');
  await StoreModel.deleteMany({});
  for (const s of rows) {
    const existing = await StoreModel.findOne({ storeCode: s.storeCode });
    if (existing) {
      idMap.set(s.id, existing._id as mongoose.Types.ObjectId);
      continue;
    }
    const doc = await StoreModel.create({
      storeCode:            s.storeCode,
      storeName:            s.storeName,
      city:                 s.city,
      state:                s.state,
      region:               s.region,
      zone:                 s.zone,
      address:              s.address,
      latitude:             s.latitude,
      longitude:            s.longitude,
      geofenceRadiusMeters: s.geofenceRadiusMeters ?? 200,
      openingTime:          s.openingTime ?? '10:00',
      closingTime:          s.closingTime ?? '22:00',
      status:               s.status ?? 'ACTIVE',
    });
    idMap.set(s.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Stores: ${rows.length} processed`);
}

// ── Step 3: Users ─────────────────────────────────────────────────────────────

async function importUsers() {
  const rows = readJson<any>('users.json');
  for (const u of rows) {
    // Match by employeeCode OR email (whichever is populated)
    const emailQuery = u.email ? { email: u.email.toLowerCase() } : null;
    const existing = await UserModel.findOne({
      $or: [
        { employeeCode: u.employeeCode },
        ...(emailQuery ? [emailQuery] : []),
      ],
    } as any);
    if (existing) {
      // Update storeId/managerId if they changed
      await UserModel.findByIdAndUpdate(existing._id, {
        storeId:   resolve(u.storeId) ?? existing.storeId,
        managerId: resolve(u.managerId) ?? existing.managerId,
      });
      idMap.set(u.id, existing._id as mongoose.Types.ObjectId);
      continue;
    }
    const hashedPwd = await hashPassword(u.password ?? 'Staff@123');
    // Generate placeholder email for employees without one
    const email = u.email || `emp.${u.employeeCode.toLowerCase()}@hometown.internal`;
    const doc = await UserModel.create({
      fullName:    u.fullName,
      email,
      mobile:      u.mobile,
      password:    hashedPwd,
      role:        u.role ?? 'STAFF',
      designation: u.designation,
      department:  u.department,
      employeeCode:u.employeeCode,
      storeId:     resolve(u.storeId),
      managerId:   resolve(u.managerId),
      status:      u.status ?? 'ACTIVE',
      joiningDate: u.joiningDate ? new Date(u.joiningDate) : undefined,
      // Denormalised fields from real dataset
      storeCode:   u.siteCode ?? u.storeCode,
      zone:        u.zone,
      city:        u.city,
      state:       u.state,
      externalId:  u.employeeCode,
    });
    idMap.set(u.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Users: ${rows.length} processed`);
}

// ── Step 4: Manager Store Mappings ────────────────────────────────────────────

async function importManagerStoreMappings() {
  const rows = readJson<any>('manager_store_mapping.json');
  await ManagerStoreMappingModel.deleteMany({});
  for (const r of rows) {
    const managerId = resolve(r.managerId);
    const storeId   = resolve(r.storeId);
    if (!managerId || !storeId) continue;
    const doc = await ManagerStoreMappingModel.create({
      managerId, storeId,
      assignedFrom: r.assignedFrom ? new Date(r.assignedFrom) : new Date(),
      assignedTill: r.assignedTill ? new Date(r.assignedTill) : undefined,
      status:       r.status ?? 'ACTIVE',
    });
    idMap.set(r.id, doc._id as mongoose.Types.ObjectId);
    // Update manager's storeId on User document + store's managerId on Store document
    await UserModel.findByIdAndUpdate(managerId, { storeId });
    await StoreModel.findByIdAndUpdate(storeId, { managerId });
  }
  console.log(`  ✓ Manager-Store Mappings: ${rows.length} inserted`);
}

// ── Step 5: Employee Store Mappings ───────────────────────────────────────────

async function importEmployeeStoreMappings() {
  const rows = readJson<any>('employee_store_mapping.json');
  await EmployeeStoreMappingModel.deleteMany({});
  for (const r of rows) {
    const employeeId = resolve(r.employeeId);
    const storeId    = resolve(r.storeId);
    if (!employeeId || !storeId) continue;
    const doc = await EmployeeStoreMappingModel.create({
      employeeId, storeId,
      assignedFrom: r.assignedFrom ? new Date(r.assignedFrom) : new Date(),
      assignedTill: r.assignedTill ? new Date(r.assignedTill) : undefined,
      status:       r.status ?? 'ACTIVE',
    });
    idMap.set(r.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Employee-Store Mappings: ${rows.length} inserted`);
}

// ── Step 6: Staff-Manager-Store Mappings ─────────────────────────────────────

async function importStaffManagerStoreMappings() {
  const rows = readJson<any>('staff_by_manager_store_mapping.json');
  await StaffManagerStoreMappingModel.deleteMany({});
  for (const r of rows) {
    const managerId = resolve(r.managerId);
    const storeId   = resolve(r.storeId);
    const staffId   = resolve(r.staffId);
    if (!managerId || !storeId || !staffId) continue;
    // Update user's managerId
    await UserModel.findByIdAndUpdate(staffId, { managerId, storeId });
    const doc = await StaffManagerStoreMappingModel.create({
      managerId, storeId, staffId,
      assignedFrom: r.assignedFrom ? new Date(r.assignedFrom) : new Date(),
      status:       r.status ?? 'ACTIVE',
    });
    idMap.set(r.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Staff-Manager-Store Mappings: ${rows.length} inserted`);
}

// ── Step 7: Employee Profiles ─────────────────────────────────────────────────

async function importEmployeeProfiles() {
  const rows = readJson<any>('employee_profiles.json');
  await EmployeeProfileModel.deleteMany({});
  for (const p of rows) {
    const userId = resolve(p.userId);
    if (!userId) continue;
    await EmployeeProfileModel.create({
      userId,
      gender:                   p.gender,
      dateOfBirth:              p.dateOfBirth ? new Date(p.dateOfBirth) : undefined,
      emergencyContactName:     p.emergencyContactName,
      emergencyContactMobile:   p.emergencyContactMobile,
      address:                  p.address,
      city:                     p.city,
      state:                    p.state,
      experienceYears:          p.experienceYears ?? 0,
      languages:                p.languages ?? [],
      skills:                   p.skills ?? [],
      profileCompletionPercentage: p.profileCompletionPercentage ?? 0,
      documentsStatus:          p.documentsStatus ?? 'PENDING',
    });
  }
  console.log(`  ✓ Employee Profiles: ${rows.length} inserted`);
}

// ── Step 8: Attendance ────────────────────────────────────────────────────────

async function importAttendance() {
  const rows = readJson<any>('attendance.json');
  for (const a of rows) {
    const userId  = resolve(a.userId);
    const storeId = resolve(a.storeId);
    if (!userId || !storeId) continue;
    const date = new Date(a.date);
    const existing = await AttendanceModel.findOne({ userId, date });
    if (existing) continue;
    await AttendanceModel.create({
      userId, storeId, date,
      status:              a.status ?? 'ABSENT',
      totalWorkingMinutes: a.totalWorkingMinutes ?? 0,
      sessions:            (a.sessions ?? []).map((s: any) => ({
        checkInTime:  s.checkInTime  ? new Date(s.checkInTime)  : undefined,
        checkOutTime: s.checkOutTime ? new Date(s.checkOutTime) : undefined,
        lateReason:   s.lateReason,
      })),
    });
  }
  console.log(`  ✓ Attendance: ${rows.length} processed`);
}

// ── Step 9: Targets ───────────────────────────────────────────────────────────

async function importTargets() {
  const rows = readJson<any>('targets.json');
  for (const t of rows) {
    const assignedToUserId = resolve(t.userId);
    const storeId          = resolve(t.storeId);
    if (!assignedToUserId) continue;
    // Use a placeholder admin ObjectId for createdBy
    const adminUser = await UserModel.findOne({ role: 'ADMIN' } as any).lean();
    const createdBy = adminUser ? adminUser._id : assignedToUserId;
    const existing = await TargetModel.findOne({
      assignedToUserId, month: t.month, targetType: t.targetType,
    });
    if (existing) continue;
    await TargetModel.create({
      title: t.title,
      targetType: t.targetType ?? 'SALES',
      assignedToUserId,
      storeId,
      month: t.month,
      targetValue:   t.targetValue ?? 0,
      achievedValue: t.achievedValue ?? 0,
      percentage:    t.percentage ?? 0,
      status:        t.status ?? 'ACTIVE',
      createdBy,
    });
  }
  console.log(`  ✓ Targets: ${rows.length} processed`);
}

// ── Step 10: Course Progress ──────────────────────────────────────────────────

async function importCourseProgress() {
  const rows = readJson<any>('course_progress.json');
  await CourseProgressModel.deleteMany({});
  for (const cp of rows) {
    const userId = resolve(cp.userId);
    if (!userId) continue;
    const courseOid = new mongoose.Types.ObjectId();
    await CourseProgressModel.create({
      userId,
      courseId:             courseOid,
      courseTitle:          cp.courseTitle,
      completionPercentage: cp.completionPercentage ?? 0,
      status:               cp.status ?? 'NOT_STARTED',
      startedAt:            cp.startedAt   ? new Date(cp.startedAt)   : undefined,
      completedAt:          cp.completedAt ? new Date(cp.completedAt) : undefined,
      lastAccessedAt:       cp.lastAccessedAt ? new Date(cp.lastAccessedAt) : undefined,
    });
  }
  console.log(`  ✓ Course Progress: ${rows.length} inserted`);
}

// ── Step 11: Assignment Submissions ──────────────────────────────────────────

async function importAssignmentSubmissions() {
  const rows = readJson<any>('assignment_submissions.json');
  await AssignmentSubmissionModel.deleteMany({});
  for (const sub of rows) {
    const userId  = resolve(sub.userId);
    const storeId = resolve(sub.storeId);
    if (!userId) continue;
    await AssignmentSubmissionModel.create({
      assignmentId: new mongoose.Types.ObjectId(),
      userId,
      textAnswer:   sub.textAnswer,
      attachmentUrl:sub.attachmentUrl,
      submittedAt:  sub.submittedAt ? new Date(sub.submittedAt) : new Date(),
      status:       sub.status ?? 'PENDING',
      reviewedBy:   sub.reviewedBy ? resolve(sub.reviewedBy) : undefined,
      reviewRemarks:sub.reviewRemarks,
    });
  }
  console.log(`  ✓ Assignment Submissions: ${rows.length} inserted`);
}

// ── Step 12: Tickets ──────────────────────────────────────────────────────────

async function importTickets() {
  const rows = readJson<any>('tickets.json');
  await TicketModel.deleteMany({});
  for (const t of rows) {
    const raisedBy  = resolve(t.raisedBy);
    const storeId   = resolve(t.storeId);
    const assignedTo= t.assignedTo ? resolve(t.assignedTo) : undefined;
    if (!raisedBy) continue;
    const doc = await TicketModel.create({
      title:       t.title,
      description: t.description,
      ticketType:  t.ticketType,
      priority:    t.priority ?? 'MEDIUM',
      status:      t.status ?? 'OPEN',
      raisedBy, assignedTo, storeId,
      comments:    [],
      attachments: t.attachments ?? [],
    });
    idMap.set(t.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Tickets: ${rows.length} inserted`);
}

// ── Step 13: Documents ────────────────────────────────────────────────────────

async function importDocuments() {
  const rows = readJson<any>('documents.json');
  await DocumentModel.deleteMany({});
  for (const d of rows) {
    const userId     = resolve(d.userId);
    const reviewedBy = d.reviewedBy ? resolve(d.reviewedBy) : undefined;
    if (!userId) continue;
    await DocumentModel.create({
      userId,
      documentType:  d.documentType,
      fileUrl:       d.fileUrl ?? '',
      status:        d.status ?? 'PENDING',
      uploadedAt:    d.uploadedAt ? new Date(d.uploadedAt) : new Date(),
      reviewedBy,
      reviewRemarks: d.reviewRemarks,
    });
  }
  console.log(`  ✓ Documents: ${rows.length} inserted`);
}

// ── Step 14: Rewards ──────────────────────────────────────────────────────────

async function importRewards() {
  const rows = readJson<any>('rewards.json');
  await RewardModel.deleteMany({});
  for (const r of rows) {
    const assignedTo = resolve(r.assignedTo);
    const issuedBy   = resolve(r.issuedBy);
    if (!assignedTo || !issuedBy) continue;
    await RewardModel.create({
      title:       r.title,
      description: r.description,
      rewardType:  r.rewardType ?? 'BADGE',
      points:      r.points ?? 0,
      badgeIcon:   r.badgeIcon,
      assignedTo, issuedBy,
      issuedAt:    r.issuedAt ? new Date(r.issuedAt) : new Date(),
    });
  }
  console.log(`  ✓ Rewards: ${rows.length} inserted`);
}

// ── Step 16: Job Profiles ─────────────────────────────────────────────────────

async function importJobProfiles() {
  const rows = readJson<any>('job_profiles.json');
  await JobProfileModel.deleteMany({});
  for (const j of rows) {
    const doc = await JobProfileModel.create({
      profileCode: j.profileCode,
      profileName: j.profileName,
      department:  j.department,
      role:        j.role,
      functions:   j.functions,
      subFunction: j.subFunction,
      status:      j.status ?? 'ACTIVE',
    });
    idMap.set(j.id, doc._id as mongoose.Types.ObjectId);
  }
  console.log(`  ✓ Job Profiles: ${rows.length} inserted`);
}

// ── Step 17: Monthly Targets ──────────────────────────────────────────────────

async function importMonthlyTargets() {
  const rows = readJson<any>('monthly_targets.json');
  await MonthlyTargetModel.deleteMany({});
  for (const t of rows) {
    const userId    = resolve(t.userId);
    const storeId   = resolve(t.storeId);
    const managerId = t.managerId ? resolve(t.managerId) : undefined;
    await MonthlyTargetModel.create({
      employeeCode:  t.employeeCode,
      userId,
      storeId,
      managerId,
      location:      t.location,
      department:    t.department,
      month:         t.month,
      targetValue:   t.targetValue ?? null,
      achievedValue: t.achievedValue ?? null,
      percentage:    t.percentage ?? null,
      status:        t.status ?? 'ACTIVE',
    });
  }
  console.log(`  ✓ Monthly Targets: ${rows.length} inserted`);
}

// ── Step 18: Daily Sales ──────────────────────────────────────────────────────

function normaliseDailySalesStatus(raw: string | null | undefined): string {
  if (!raw) return 'ABSENT';
  const v = String(raw).trim().toUpperCase();
  if (v.includes('W/OFF') || v.includes('WEEK') || v === 'W/OFF') return 'WEEK_OFF';
  if (v === 'LEAVE') return 'LEAVE';
  if (v === '-' || v === '') return 'ABSENT';
  return 'WORKING';
}

async function importDailySales() {
  const rows = readJson<any>('daily_sales.json');
  await DailySalesModel.deleteMany({});
  for (const d of rows) {
    const userId    = resolve(d.userId);
    const storeId   = resolve(d.storeId);
    const managerId = d.managerId ? resolve(d.managerId) : undefined;
    const status    = d.status ?? normaliseDailySalesStatus(d.rawValue);
    try {
      await DailySalesModel.create({
        employeeCode:     d.employeeCode,
        userId,
        storeId,
        managerId,
        date:             new Date(d.date),
        department:       d.department,
        status,
        achievementValue: d.achievementValue ?? null,
        rawValue:         d.rawValue,
      });
    } catch {
      // Skip duplicate date per employee (unique index)
    }
  }
  console.log(`  ✓ Daily Sales: ${rows.length} processed`);
}

// ── Step 15: Skill Matrix ─────────────────────────────────────────────────────

async function importSkillMatrix() {
  const rows = readJson<any>('skill_matrix.json');
  await SkillMatrixModel.deleteMany({});
  for (const sm of rows) {
    const userId    = resolve(sm.userId);
    const storeId   = resolve(sm.storeId);
    const managerId = sm.managerId ? resolve(sm.managerId) : undefined;
    if (!userId) continue;
    await SkillMatrixModel.create({
      userId, storeId, managerId,
      skills: (sm.skills ?? []).map((s: any) => ({
        skillName:      s.skillName,
        category:       s.category,
        currentLevel:   s.currentLevel ?? 'BEGINNER',
        targetLevel:    s.targetLevel  ?? 'INTERMEDIATE',
        score:          s.score ?? 0,
        lastAssessedAt: s.lastAssessedAt ? new Date(s.lastAssessedAt) : undefined,
      })),
      overallScore: sm.overallScore ?? 0,
      status:       sm.status ?? 'NEEDS_TRAINING',
    });
  }
  console.log(`  ✓ Skill Matrix: ${rows.length} inserted`);
}

// ── Main ──────────────────────────────────────────────────────────────────────

async function run() {
  console.log('\n📥 ON TRACK — JSON Dataset Import');
  console.log('=====================================');
  console.log(`📡 Connecting to MongoDB: ${env.MONGO_URI}`);
  await mongoose.connect(env.MONGO_URI);
  console.log('✅ Connected\n');

  // Drop old synthetic seed data first so real data takes over
  console.log('\nClearing old synthetic seed data...');
  await UserModel.deleteMany({ employeeCode: { $regex: /^EMP\d/ } } as any);
  await UserModel.deleteMany({ email: { $regex: /@hometown\.com$/ }, role: { $ne: 'ADMIN' } } as any);
  await StoreModel.deleteMany({ storeCode: { $regex: /^HT0/ } } as any);
  await StoreModel.deleteMany({ storeCode: { $regex: /^\d{5}$/, $not: /^603[6-9]|^604\d|^605\d|^606\d|^609|^613|^614|^615|^635/ } } as any);
  await MonthlyTargetModel.deleteMany({});
  await DailySalesModel.deleteMany({});
  await JobProfileModel.deleteMany({});
  console.log('  ✓ Old synthetic data cleared\n');

  console.log('Step  1: Importing roles...');          await importRoles();
  console.log('Step  2: Importing stores...');         await importStores();
  console.log('Step  3: Importing users...');          await importUsers();
  console.log('Step  4: Manager-store mappings...');   await importManagerStoreMappings();
  console.log('Step  5: Employee-store mappings...');  await importEmployeeStoreMappings();
  console.log('Step  6: Staff-manager-store maps...');  await importStaffManagerStoreMappings();
  console.log('Step  7: Employee profiles...');        await importEmployeeProfiles();
  console.log('Step  8: Attendance records...');       await importAttendance();
  console.log('Step  9: Targets...');                  await importTargets();
  console.log('Step 10: Course progress...');          await importCourseProgress();
  console.log('Step 11: Assignment submissions...');   await importAssignmentSubmissions();
  console.log('Step 12: Tickets...');                  await importTickets();
  console.log('Step 13: Documents...');                await importDocuments();
  console.log('Step 14: Rewards...');                  await importRewards();
  console.log('Step 15: Skill matrix...');             await importSkillMatrix();
  console.log('Step 16: Job profiles...');             await importJobProfiles();
  console.log('Step 17: Monthly targets...');          await importMonthlyTargets();
  console.log('Step 18: Daily sales...');              await importDailySales();

  console.log('\n=====================================');
  console.log('✅ Dataset import completed successfully!');
  console.log(`📊 ID map size: ${idMap.size} entries`);
  console.log('=====================================\n');

  await mongoose.disconnect();
  process.exit(0);
}

run().catch((err) => {
  console.error('\n❌ Import failed:', err);
  mongoose.disconnect().then(() => process.exit(1));
});
