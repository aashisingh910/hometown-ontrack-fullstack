import mongoose from 'mongoose';
import { UserModel } from '../users/user.model';
import { StoreModel } from '../stores/store.model';
import { AttendanceModel } from '../attendance/attendance.model';
import { TargetModel } from '../targets/target.model';
import { TicketModel } from '../tickets/ticket.model';
import { DocumentModel } from '../documents/document.model';
import { RewardModel } from '../rewards/reward.model';
import { AssignmentSubmissionModel } from '../assignments/assignment.model';
import { Role } from '../../common/constants/roles';
import { TargetStatus, DocumentStatus, TicketStatus, UserStatus, StoreStatus } from '../../common/constants/status';
import { StaffManagerStoreMappingModel } from './models/staff-manager-store-mapping.model';
import { ManagerStoreMappingModel } from './models/manager-store-mapping.model';
import { EmployeeStoreMappingModel } from './models/employee-store-mapping.model';
import { EmployeeProfileModel } from './models/employee-profile.model';
import { CourseProgressModel } from './models/course-progress.model';
import { SkillMatrixModel } from './models/skill-matrix.model';

export class TeamsRepository {
  // ── Mapping CRUD ────────────────────────────────────────────────────────────

  async createStaffMapping(managerId: string, storeId: string, staffId: string, createdBy?: string) {
    return StaffManagerStoreMappingModel.findOneAndUpdate(
      { managerId, storeId, staffId },
      { $set: { status: 'ACTIVE', assignedFrom: new Date(), assignedTill: undefined, createdBy } },
      { upsert: true, new: true }
    );
  }

  async deactivateStaffMapping(staffId: string) {
    return StaffManagerStoreMappingModel.updateMany(
      { staffId, status: 'ACTIVE' },
      { $set: { status: 'INACTIVE', assignedTill: new Date() } }
    );
  }

  async changeStaffStore(staffId: string, newStoreId: string, managerId: string, createdBy?: string) {
    await this.deactivateStaffMapping(staffId);
    await EmployeeStoreMappingModel.updateMany(
      { employeeId: staffId, status: 'ACTIVE' },
      { $set: { status: 'INACTIVE', assignedTill: new Date() } }
    );
    await UserModel.findByIdAndUpdate(staffId, { storeId: newStoreId });
    await EmployeeStoreMappingModel.create({
      employeeId: staffId, storeId: newStoreId, createdBy,
    });
    return this.createStaffMapping(managerId, newStoreId, staffId, createdBy);
  }

  async changeStaffManager(staffId: string, newManagerId: string, createdBy?: string) {
    const user = await UserModel.findById(staffId).select('storeId').lean();
    if (!user?.storeId) throw new Error('Staff has no assigned store');
    await this.deactivateStaffMapping(staffId);
    await UserModel.findByIdAndUpdate(staffId, { managerId: newManagerId });
    return this.createStaffMapping(String(newManagerId), String(user.storeId), staffId, createdBy);
  }

  // ── Team queries ─────────────────────────────────────────────────────────────

  /** Staff IDs for a manager (optionally filtered by store) */
  async getStaffIds(managerId: string, storeId?: string): Promise<string[]> {
    const filter: Record<string, unknown> = { managerId, status: 'ACTIVE' };
    if (storeId) filter.storeId = storeId;
    const maps = await StaffManagerStoreMappingModel.find(filter).select('staffId').lean();
    return maps.map((m) => String(m.staffId));
  }

  /** Full staff list with rich profile data (used by both admin and manager) */
  async getTeamMembers(
    staffIds: string[],
    skip: number,
    limit: number
  ) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const endOfDay = new Date(today);
    endOfDay.setHours(23, 59, 59, 999);

    const currentMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;

    const objectIds = staffIds.map((id) => new mongoose.Types.ObjectId(id));

    const [users, profiles, todayAttendances, monthTargets, courseProgresses,
           pendingSubmissions, openTickets, rewardCounts, skillMatrices] = await Promise.all([
      UserModel.find({ _id: { $in: objectIds } })
        .populate('storeId', 'storeCode storeName city region zone')
        .populate('managerId', 'fullName email')
        .select('-password -permissions')
        .skip(skip)
        .limit(limit)
        .lean(),

      EmployeeProfileModel.find({ userId: { $in: objectIds } }).lean(),

      AttendanceModel.find({
        userId: { $in: objectIds },
        date: { $gte: today, $lte: endOfDay },
      }).lean(),

      TargetModel.find({
        assignedToUserId: { $in: objectIds },
        month: currentMonth,
        status: TargetStatus.ACTIVE,
      } as any).lean(),

      CourseProgressModel.find({ userId: { $in: objectIds } }).lean(),

      AssignmentSubmissionModel.find({
        userId: { $in: objectIds },
        status: DocumentStatus.PENDING,
      } as any).lean(),

      TicketModel.find({
        raisedBy: { $in: objectIds },
        status: { $in: [TicketStatus.OPEN, TicketStatus.IN_PROGRESS] },
      } as any).lean(),

      RewardModel.aggregate([
        { $match: { assignedTo: { $in: objectIds } } },
        { $group: { _id: '$assignedTo', count: { $sum: 1 } } },
      ]),

      SkillMatrixModel.find({ userId: { $in: objectIds } }).lean(),
    ]);

    // Build lookup maps
    const profileMap = new Map(profiles.map((p) => [String(p.userId), p]));
    const attendanceMap = new Map(todayAttendances.map((a) => [String(a.userId), a]));
    const targetMap = new Map(monthTargets.map((t) => [String(t.assignedToUserId), t]));
    const skillMap = new Map(skillMatrices.map((s) => [String(s.userId), s]));
    const rewardMap = new Map(rewardCounts.map((r: any) => [String(r._id), r.count]));

    const submissionCountMap = pendingSubmissions.reduce((acc: Map<string, number>, sub: any) => {
      const k = String(sub.userId);
      acc.set(k, (acc.get(k) || 0) + 1);
      return acc;
    }, new Map<string, number>());

    const ticketCountMap = openTickets.reduce((acc: Map<string, number>, t: any) => {
      const k = String(t.raisedBy);
      acc.set(k, (acc.get(k) || 0) + 1);
      return acc;
    }, new Map<string, number>());

    const courseMap = courseProgresses.reduce((acc: Map<string, { total: number; completed: number }>, cp: any) => {
      const k = String(cp.userId);
      const cur = acc.get(k) || { total: 0, completed: 0 };
      cur.total++;
      if (cp.status === 'COMPLETED') cur.completed++;
      acc.set(k, cur);
      return acc;
    }, new Map());

    return users.map((u) => {
      const uid = String(u._id);
      const att = attendanceMap.get(uid);
      const tgt = targetMap.get(uid);
      const skill = skillMap.get(uid);
      const course = courseMap.get(uid) || { total: 0, completed: 0 };
      const profile = profileMap.get(uid);

      return {
        id: uid,
        fullName: u.fullName,
        email: u.email,
        mobile: u.mobile,
        designation: u.designation,
        department: u.department,
        employeeCode: u.employeeCode,
        status: u.status,
        store: u.storeId,
        manager: u.managerId,
        profile: profile
          ? {
              skills: profile.skills,
              experienceYears: profile.experienceYears,
              documentsStatus: profile.documentsStatus,
              profileCompletionPercentage: profile.profileCompletionPercentage,
            }
          : null,
        attendanceToday: att
          ? {
              status: att.status,
              checkInTime: att.sessions?.[0]?.checkInTime,
              checkOutTime: att.sessions?.[0]?.checkOutTime,
            }
          : { status: 'NOT_CHECKED_IN' },
        performance: {
          targetPercentage: tgt?.percentage ?? 0,
          courseCompletion:
            course.total > 0
              ? Math.round((course.completed / course.total) * 100)
              : 0,
          skillScore: skill?.overallScore ?? 0,
        },
        activity: {
          pendingAssignments: submissionCountMap.get(uid) ?? 0,
          openTickets: ticketCountMap.get(uid) ?? 0,
          rewardsCount: rewardMap.get(uid) ?? 0,
        },
        documentsStatus: profile?.documentsStatus ?? 'PENDING',
      };
    });
  }

  /** Summary card numbers for the team header */
  async getTeamSummary(staffIds: string[]) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const endOfDay = new Date(today);
    endOfDay.setHours(23, 59, 59, 999);
    const currentMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;

    const objectIds = staffIds.map((id) => new mongoose.Types.ObjectId(id));

    const [attendances, targets, pendingSubmissions, openTickets] = await Promise.all([
      AttendanceModel.find({
        userId: { $in: objectIds },
        date: { $gte: today, $lte: endOfDay },
      }).select('status').lean(),

      TargetModel.find({
        assignedToUserId: { $in: objectIds },
        month: currentMonth,
        status: TargetStatus.ACTIVE,
      } as any).select('percentage').lean(),

      AssignmentSubmissionModel.countDocuments({
        userId: { $in: objectIds },
        status: DocumentStatus.PENDING,
      } as any),

      TicketModel.countDocuments({
        raisedBy: { $in: objectIds },
        status: { $in: [TicketStatus.OPEN, TicketStatus.IN_PROGRESS] },
      } as any),
    ]);

    const present  = attendances.filter((a) => a.status === 'PRESENT').length;
    const late     = attendances.filter((a) => a.status === 'LATE').length;
    const absent   = staffIds.length - attendances.length;
    const avgTarget =
      targets.length > 0
        ? Math.round(targets.reduce((s, t) => s + (t.percentage || 0), 0) / targets.length)
        : 0;
    const checkedIn = attendances.length;
    const avgAttendance =
      staffIds.length > 0 ? Math.round((checkedIn / staffIds.length) * 100) : 0;

    return {
      totalStaff: staffIds.length,
      presentToday: present,
      absentToday: absent,
      lateToday: late,
      averageAttendance: avgAttendance,
      averageTarget: avgTarget,
      pendingSubmissions,
      openTickets,
    };
  }

  // ── Individual profile ───────────────────────────────────────────────────────

  async getStaffProfile(staffId: string) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const endOfDay = new Date(today);
    endOfDay.setHours(23, 59, 59, 999);

    const oid = new mongoose.Types.ObjectId(staffId);

    const [user, profile, mapping, attendance, targets, courseProgress,
           submissions, tickets, rewards, skillMatrix] = await Promise.all([
      UserModel.findById(oid)
        .populate('storeId', 'storeCode storeName city region zone address')
        .populate('managerId', 'fullName email mobile designation')
        .select('-password')
        .lean(),

      EmployeeProfileModel.findOne({ userId: oid }).lean(),

      StaffManagerStoreMappingModel.findOne({ staffId: oid, status: 'ACTIVE' })
        .populate('managerId', 'fullName email')
        .populate('storeId', 'storeCode storeName city')
        .lean(),

      AttendanceModel.find({
        userId: oid,
        date: { $gte: today, $lte: endOfDay },
      }).lean(),

      TargetModel.find({ assignedToUserId: oid }).sort({ createdAt: -1 }).limit(6).lean(),

      CourseProgressModel.find({ userId: oid }).lean(),

      AssignmentSubmissionModel.find({ userId: oid })
        .populate('assignmentId', 'title')
        .sort({ submittedAt: -1 })
        .limit(10)
        .lean(),

      TicketModel.find({ raisedBy: oid })
        .sort({ createdAt: -1 })
        .limit(10)
        .lean(),

      RewardModel.find({ assignedTo: oid })
        .populate('issuedBy', 'fullName')
        .sort({ issuedAt: -1 })
        .limit(10)
        .lean(),

      SkillMatrixModel.findOne({ userId: oid }).lean(),
    ]);

    return {
      user,
      profile,
      mapping,
      attendanceToday: attendance[0] || null,
      targets,
      courseProgress,
      submissions,
      tickets,
      rewards,
      skillMatrix,
    };
  }

  // ── Admin — all staff without specific manager filter ──────────────────────

  async getAllStaffIds(filter: Record<string, unknown> = {}): Promise<string[]> {
    const users = await UserModel.find({ role: Role.STAFF, ...filter } as any).select('_id').lean();
    return users.map((u) => String(u._id));
  }

  async getStaffIdsByStore(storeId: string): Promise<string[]> {
    const maps = await StaffManagerStoreMappingModel.find({
      storeId, status: 'ACTIVE',
    }).select('staffId').lean();
    return maps.map((m) => String(m.staffId));
  }

  async bulkCreateMappings(
    entries: Array<{ managerId: string; storeId: string; staffId: string }>,
    createdBy?: string
  ) {
    const results = { success: 0, failed: 0, errors: [] as string[] };
    for (const entry of entries) {
      try {
        await this.createStaffMapping(entry.managerId, entry.storeId, entry.staffId, createdBy);
        results.success++;
      } catch (err: any) {
        results.failed++;
        results.errors.push(`${entry.staffId}: ${err.message}`);
      }
    }
    return results;
  }

  // ── Store / Manager lookup ───────────────────────────────────────────────────

  async getManagerStore(managerId: string) {
    const mapping = await ManagerStoreMappingModel.findOne({
      managerId, status: 'ACTIVE',
    }).populate('storeId').lean();
    return mapping?.storeId ?? null;
  }

  // ── Staff CRUD ────────────────────────────────────────────────────────────────

  async createStaff(body: Record<string, unknown>, createdBy?: string) {
    const { hashPassword } = await import('../../common/utils/password');
    const hashed = await hashPassword((body.password as string) || 'Staff@123');

    const empCode  = String(body.employeeCode || '');
    const email    = (body.email as string) || `emp.${empCode.toLowerCase()}@hometown.internal`;
    const storeOid = body.storeId   ? new mongoose.Types.ObjectId(String(body.storeId))   : undefined;
    const mgrOid   = body.managerId ? new mongoose.Types.ObjectId(String(body.managerId)) : undefined;

    const user = await UserModel.create({
      fullName:    String(body.fullName || ''),
      email,
      mobile:      String(body.mobile || ''),
      password:    hashed,
      role:        Role.STAFF,
      designation: String(body.designation || ''),
      department:  String(body.department  || ''),
      employeeCode: empCode,
      storeId:     storeOid,
      managerId:   mgrOid,
      zone:        String(body.zone || ''),
      status:      (body.status as UserStatus) || UserStatus.ACTIVE,
      permissions: [],
    });

    if (storeOid && mgrOid) {
      await this.createStaffMapping(String(mgrOid), String(storeOid), String(user._id), createdBy);
      await EmployeeStoreMappingModel.create({
        employeeId: user._id, storeId: storeOid,
        assignedFrom: new Date(), status: 'ACTIVE',
      });
    }

    return user;
  }

  async updateStaff(staffId: string, body: Record<string, unknown>) {
    const allowed = ['fullName','email','mobile','designation','department','band','zone','status'];
    const update: Record<string, unknown> = {};
    for (const key of allowed) {
      if (body[key] !== undefined) update[key] = body[key];
    }
    const user = await UserModel.findByIdAndUpdate(
      staffId, { $set: update }, { new: true }
    ).select('-password').lean();
    if (!user) throw new Error('Staff not found');
    return user;
  }

  async deleteStaff(staffId: string, hard = false) {
    const oid = new mongoose.Types.ObjectId(staffId);
    if (hard) {
      await StaffManagerStoreMappingModel.deleteMany({ staffId: oid } as any);
      await EmployeeStoreMappingModel.deleteMany({ employeeId: oid } as any);
      await UserModel.findByIdAndDelete(oid);
      return { deleted: true, hard: true };
    }
    await UserModel.findByIdAndUpdate(oid, { status: UserStatus.INACTIVE });
    await StaffManagerStoreMappingModel.updateMany(
      { staffId: oid, status: 'ACTIVE' } as any,
      { $set: { status: 'INACTIVE', assignedTill: new Date() } },
    );
    return { deleted: true, hard: false };
  }

  // ── National summary ─────────────────────────────────────────────────────────

  async getNationalSummary() {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const endOfDay = new Date(today);
    endOfDay.setHours(23, 59, 59, 999);
    const currentMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;

    const [
      totalStaff, totalManagers, totalStores,
      activeStaff, inactiveStaff,
      staffWithoutStore, staffWithoutManager,
      todayAttendances, monthTargets,
      pendingDocuments, pendingSubmissions, openTickets,
    ] = await Promise.all([
      UserModel.countDocuments({ role: Role.STAFF } as any),
      UserModel.countDocuments({ role: Role.MANAGER } as any),
      StoreModel.countDocuments({ status: StoreStatus.ACTIVE } as any),
      UserModel.countDocuments({ role: Role.STAFF, status: UserStatus.ACTIVE } as any),
      UserModel.countDocuments({ role: Role.STAFF, status: UserStatus.INACTIVE } as any),
      UserModel.countDocuments({ role: Role.STAFF, $or: [{ storeId: null }, { storeId: { $exists: false } }] } as any),
      UserModel.countDocuments({ role: Role.STAFF, $or: [{ managerId: null }, { managerId: { $exists: false } }] } as any),
      AttendanceModel.find({
        date: { $gte: today, $lte: endOfDay },
      }).select('status userId').lean(),
      TargetModel.find({
        month: currentMonth,
        status: TargetStatus.ACTIVE,
        assignedToUserId: { $exists: true },
      } as any).select('percentage').lean(),
      DocumentModel.countDocuments({ approvalStatus: DocumentStatus.PENDING } as any),
      AssignmentSubmissionModel.countDocuments({ status: DocumentStatus.PENDING } as any),
      TicketModel.countDocuments({ status: { $in: [TicketStatus.OPEN, TicketStatus.IN_PROGRESS] } } as any),
    ]);

    const present = todayAttendances.filter((a) => a.status === 'PRESENT').length;
    const late    = todayAttendances.filter((a) => a.status === 'LATE').length;
    const absent  = Math.max(activeStaff - todayAttendances.length, 0);
    const avgAttendance = activeStaff > 0 ? Math.round((todayAttendances.length / activeStaff) * 100) : 0;
    const avgTarget = monthTargets.length > 0
      ? Math.round(monthTargets.reduce((s, t) => s + (t.percentage || 0), 0) / monthTargets.length)
      : 0;

    return {
      totalStaff, totalManagers, totalStores,
      activeStaff, inactiveStaff,
      staffWithoutStore, staffWithoutManager,
      presentToday: present, absentToday: absent, lateToday: late,
      averageAttendance: avgAttendance, averageTarget: avgTarget,
      averageLearning: 0,
      pendingDocuments, pendingSubmissions, openTickets,
    };
  }

  // ── Unmapped staff ────────────────────────────────────────────────────────────

  async getUnmappedStaff() {
    const allStaff = await UserModel.find({ role: Role.STAFF } as any)
      .populate('storeId', 'storeCode storeName city status')
      .populate('managerId', 'fullName email status')
      .select('-password')
      .lean();

    const staffIds = allStaff.map((u) => new mongoose.Types.ObjectId(String(u._id)));

    const [empStoreMaps, staffMgrStoreMaps] = await Promise.all([
      EmployeeStoreMappingModel.find({
        employeeId: { $in: staffIds }, status: 'ACTIVE',
      }).select('employeeId').lean(),
      StaffManagerStoreMappingModel.find({
        staffId: { $in: staffIds }, status: 'ACTIVE',
      }).select('staffId').lean(),
    ]);

    const empStoreSet = new Set(empStoreMaps.map((m) => String(m.employeeId)));
    const staffMgrSet = new Set(staffMgrStoreMaps.map((m) => String(m.staffId)));

    const results = [];
    for (const u of allStaff) {
      const uid = String(u._id);
      const storeObj = u.storeId as any;
      const mgrObj   = u.managerId as any;

      const hasStore = !!u.storeId;
      const hasManager = !!u.managerId;
      const hasEmpStoreMapping = empStoreSet.has(uid);
      const hasStaffMgrStoreMapping = staffMgrSet.has(uid);
      const storeInactive = storeObj && storeObj.status === 'INACTIVE';
      const managerInactive = mgrObj && mgrObj.status === 'INACTIVE';

      const isUnmapped = !hasStore || !hasManager || !hasEmpStoreMapping ||
        !hasStaffMgrStoreMapping || storeInactive || managerInactive;

      if (isUnmapped) {
        results.push({
          id: uid,
          fullName: u.fullName,
          email: u.email,
          mobile: u.mobile,
          employeeCode: u.employeeCode,
          designation: u.designation,
          department: u.department,
          status: u.status,
          store: u.storeId,
          manager: u.managerId,
          mappingStatus: {
            hasStore,
            hasManager,
            hasEmployeeStoreMapping: hasEmpStoreMapping,
            hasStaffManagerStoreMapping: hasStaffMgrStoreMapping,
            storeInactive,
            managerInactive,
          },
          issues: [
            !hasStore && 'No store assigned',
            !hasManager && 'No manager assigned',
            !hasEmpStoreMapping && 'Employee-store mapping missing',
            !hasStaffMgrStoreMapping && 'Staff-manager-store mapping missing',
            storeInactive && 'Assigned store is inactive',
            managerInactive && 'Assigned manager is inactive',
          ].filter(Boolean),
        });
      }
    }
    return results;
  }

  // ── Store-manager mapping view ────────────────────────────────────────────────

  async getStoreManagerMapping() {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const endOfDay = new Date(today);
    endOfDay.setHours(23, 59, 59, 999);
    const currentMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;

    const stores = await StoreModel.find()
      .populate('managerId', 'fullName email mobile designation department')
      .lean();

    const storeIds = stores.map((s) => new mongoose.Types.ObjectId(String(s._id)));

    const [staffCounts, activeCounts, todayAtt, monthTargets, openTickets] = await Promise.all([
      UserModel.aggregate([
        { $match: { role: Role.STAFF as string, storeId: { $in: storeIds } } },
        { $group: { _id: '$storeId', total: { $sum: 1 }, active: { $sum: { $cond: [{ $eq: ['$status', UserStatus.ACTIVE] }, 1, 0] } } } },
      ]),
      UserModel.aggregate([
        { $match: { role: Role.STAFF as string, storeId: { $in: storeIds }, status: UserStatus.ACTIVE as string } },
        { $group: { _id: '$storeId', count: { $sum: 1 } } },
      ]),
      AttendanceModel.aggregate([
        { $match: { storeId: { $in: storeIds }, date: { $gte: today, $lte: endOfDay } } },
        { $group: { _id: '$storeId', count: { $sum: 1 } } },
      ]),
      TargetModel.aggregate([
        { $match: { storeId: { $in: storeIds }, month: currentMonth, status: TargetStatus.ACTIVE } },
        { $group: { _id: '$storeId', avgPct: { $avg: '$percentage' } } },
      ]),
      TicketModel.aggregate([
        { $match: { storeId: { $in: storeIds }, status: { $in: [TicketStatus.OPEN, TicketStatus.IN_PROGRESS] } } },
        { $group: { _id: '$storeId', count: { $sum: 1 } } },
      ]),
    ]);

    const staffMap   = new Map(staffCounts.map((r: any) => [String(r._id), r]));
    const attMap     = new Map(todayAtt.map((r: any) => [String(r._id), r.count]));
    const targetMap  = new Map(monthTargets.map((r: any) => [String(r._id), Math.round(r.avgPct || 0)]));
    const ticketMap  = new Map(openTickets.map((r: any) => [String(r._id), r.count]));

    return stores.map((s) => {
      const sid   = String(s._id);
      const staff = staffMap.get(sid);
      return {
        id: sid,
        storeCode: s.storeCode,
        storeName: s.storeName,
        city: s.city,
        state: s.state,
        region: s.region,
        zone: s.zone,
        status: s.status,
        manager: s.managerId,
        totalStaff: staff?.total ?? 0,
        activeStaff: staff?.active ?? 0,
        presentToday: attMap.get(sid) ?? 0,
        targetPercentage: targetMap.get(sid) ?? 0,
        openTickets: ticketMap.get(sid) ?? 0,
      };
    });
  }

  // ── Assign manager to store ───────────────────────────────────────────────────

  async assignManagerToStore(managerId: string, storeId: string, createdBy?: string) {
    await ManagerStoreMappingModel.updateMany(
      { storeId, status: 'ACTIVE' },
      { $set: { status: 'INACTIVE', assignedTill: new Date() } }
    );
    await ManagerStoreMappingModel.create({
      managerId, storeId, assignedFrom: new Date(), status: 'ACTIVE', createdBy,
    });
    await StoreModel.findByIdAndUpdate(storeId, { managerId });
    await UserModel.findByIdAndUpdate(managerId, { storeId });
    return { managerId, storeId };
  }

  // ── Filter options ────────────────────────────────────────────────────────────

  async getFilterOptions() {
    const [regions, stores, managers, departments] = await Promise.all([
      StoreModel.distinct('region').exec(),
      StoreModel.find({ status: StoreStatus.ACTIVE } as any).select('_id storeCode storeName city').lean(),
      UserModel.find({ role: Role.MANAGER, status: UserStatus.ACTIVE } as any).select('_id fullName email').lean(),
      UserModel.distinct('department', { role: Role.STAFF } as any).exec(),
    ]);
    return { regions, stores, managers, departments };
  }

  // ── Mapping status per staff ──────────────────────────────────────────────────

  async getMappingStatusMap(staffIds: string[]): Promise<Map<string, object>> {
    const oids = staffIds.map((id) => new mongoose.Types.ObjectId(id));
    const [empStoreMaps, staffMgrMaps] = await Promise.all([
      EmployeeStoreMappingModel.find({ employeeId: { $in: oids }, status: 'ACTIVE' }).select('employeeId').lean(),
      StaffManagerStoreMappingModel.find({ staffId: { $in: oids }, status: 'ACTIVE' }).select('staffId').lean(),
    ]);
    const empStoreSet = new Set(empStoreMaps.map((m) => String(m.employeeId)));
    const staffMgrSet = new Set(staffMgrMaps.map((m) => String(m.staffId)));
    const result = new Map<string, object>();
    for (const id of staffIds) {
      result.set(id, {
        hasStore: false, // filled per-user in caller
        hasManager: false,
        hasEmployeeStoreMapping: empStoreSet.has(id),
        hasStaffManagerStoreMapping: staffMgrSet.has(id),
      });
    }
    return result;
  }
}

export const teamsRepository = new TeamsRepository();
