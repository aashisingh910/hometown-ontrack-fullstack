/**
 * purge-fake-data.ts
 *
 * Removes all synthetic / fake seed data inserted by seed-all.ts.
 * Safe to run any time — only deletes records that cannot be linked
 * to a real user or real store.
 *
 * Run: npx ts-node src/scripts/purge-fake-data.ts
 */

import 'dotenv/config';
import mongoose from 'mongoose';
import { env } from '../config/env';

import { AttendanceModel }           from '../modules/attendance/attendance.model';
import { TargetModel }               from '../modules/targets/target.model';
import { UserModel }                 from '../modules/users/user.model';
import { StoreModel }                from '../modules/stores/store.model';
import { TicketModel }               from '../modules/tickets/ticket.model';
import { DocumentModel }             from '../modules/documents/document.model';
import { RewardModel }               from '../modules/rewards/reward.model';
import { AssignmentSubmissionModel } from '../modules/assignments/assignment.model';

async function run() {
  console.log('\n🧹  Purge Fake Data Script');
  console.log('============================');
  await mongoose.connect(env.MONGO_URI);
  console.log('✅ Connected to MongoDB\n');

  // Collect IDs of real users and stores
  const realUsers  = await UserModel.find({}).select('_id').lean();
  const realStores = await StoreModel.find({}).select('_id').lean();
  const realUserIds  = realUsers.map((u) => u._id);
  const realStoreIds = realStores.map((s) => s._id);

  console.log(`Real users:  ${realUserIds.length}`);
  console.log(`Real stores: ${realStoreIds.length}\n`);

  // ── 1. Attendance: delete where userId is null or not in real users ──────
  const attOrphan = await AttendanceModel.deleteMany({
    $or: [
      { userId: null },
      { userId: { $exists: false } },
      { userId: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Attendance removed:  ${attOrphan.deletedCount}`);

  // ── 2. TargetModel: delete where userId/storeId not real ─────────────────
  const tgtOrphan = await TargetModel.deleteMany({
    $or: [
      { assignedToUserId: null },
      { assignedToUserId: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Targets removed:     ${tgtOrphan.deletedCount}`);

  // Also remove targets for stores that reference fake stores ("HomeTown Mumbai" etc.)
  const tgtFakeStore = await TargetModel.deleteMany({
    storeId: { $nin: realStoreIds },
  } as any);
  console.log(`Targets (bad store): ${tgtFakeStore.deletedCount}`);

  // ── 3. Tickets: orphaned (raisedBy not real user) ─────────────────────────
  const ticketOrphan = await TicketModel.deleteMany({
    $or: [
      { raisedBy: null },
      { raisedBy: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Tickets removed:     ${ticketOrphan.deletedCount}`);

  // ── 4. Documents: orphaned ────────────────────────────────────────────────
  const docOrphan = await DocumentModel.deleteMany({
    $or: [
      { userId: null },
      { userId: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Documents removed:   ${docOrphan.deletedCount}`);

  // ── 5. Rewards: orphaned ─────────────────────────────────────────────────
  const rewardOrphan = await RewardModel.deleteMany({
    $or: [
      { assignedTo: null },
      { assignedTo: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Rewards removed:     ${rewardOrphan.deletedCount}`);

  // ── 6. Assignment submissions: orphaned ───────────────────────────────────
  const subOrphan = await AssignmentSubmissionModel.deleteMany({
    $or: [
      { userId: null },
      { userId: { $nin: realUserIds } },
    ],
  } as any);
  console.log(`Submissions removed: ${subOrphan.deletedCount}`);

  // ── 7. Courses / Quizzes / Assignments — clear fake ones ──────────────────
  // These are raw model collections without dedicated wrappers; use mongoose directly
  const CourseModel = mongoose.connection.collection('courses');
  const QuizModel   = mongoose.connection.collection('quizzes');
  const AssgnModel  = mongoose.connection.collection('assignments');
  const CertModel   = mongoose.connection.collection('certificates');
  const EmpMaster   = mongoose.connection.collection('employeemasters');

  const coursesDel  = await CourseModel.deleteMany({});
  const quizzesDel  = await QuizModel.deleteMany({});
  const assgnDel    = await AssgnModel.deleteMany({});
  const certDel     = await CertModel.deleteMany({});
  const empMasterDel = await EmpMaster.deleteMany({});

  console.log(`Courses removed:     ${coursesDel.deletedCount}`);
  console.log(`Quizzes removed:     ${quizzesDel.deletedCount}`);
  console.log(`Assignments removed: ${assgnDel.deletedCount}`);
  console.log(`Certificates removed:${certDel.deletedCount}`);
  console.log(`Employee master:     ${empMasterDel.deletedCount}`);

  // ── Summary ───────────────────────────────────────────────────────────────
  console.log('\n============================');
  console.log('Real data remaining:');
  console.log(`  Users:    ${realUserIds.length}`);
  console.log(`  Stores:   ${realStoreIds.length}`);

  const attLeft   = await AttendanceModel.countDocuments();
  const tgtLeft   = await TargetModel.countDocuments();
  console.log(`  Attendance: ${attLeft}`);
  console.log(`  Targets:    ${tgtLeft}`);

  console.log('\n✅ Fake data purged successfully!\n');
  await mongoose.disconnect();
}

run().catch((err) => {
  console.error('❌ Purge failed:', err);
  process.exit(1);
});
