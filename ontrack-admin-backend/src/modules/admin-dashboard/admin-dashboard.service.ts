import { UserModel } from '../users/user.model';
import { StoreModel } from '../stores/store.model';
import { RegionModel } from '../regions/region.model';
import { AttendanceModel } from '../attendance/attendance.model';
import { TargetModel } from '../targets/target.model';
import { TicketModel } from '../tickets/ticket.model';
import { LeaveModel } from '../leaves/leave.model';
import { CourseModel } from '../courses/course.model';
import { AssignmentModel } from '../assignments/assignment.model';
import { ChecklistModel } from '../checklists/checklist.model';
import { DocumentModel } from '../documents/document.model';

export class AdminDashboardService {
  async getKPIs() {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const [
      totalStores, totalRegions, totalManagers, totalStaff,
      presentToday, totalStaffForAttendance,
      activeTargets, openTickets, activeCourses,
      activeAssignments, activeChecklists, pendingDocuments, pendingLeaves,
    ] = await Promise.all([
      StoreModel.countDocuments({ status: 'ACTIVE' } as any),
      RegionModel.countDocuments({ status: 'ACTIVE' } as any),
      UserModel.countDocuments({ role: 'MANAGER', status: 'ACTIVE' } as any),
      UserModel.countDocuments({ role: 'STAFF', status: 'ACTIVE' } as any),
      AttendanceModel.countDocuments({ date: { $gte: today }, status: 'PRESENT' } as any),
      UserModel.countDocuments({ role: 'STAFF', status: 'ACTIVE' } as any),
      TargetModel.find({ status: 'ACTIVE' } as any),
      TicketModel.countDocuments({ status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any),
      CourseModel.countDocuments({ status: 'ACTIVE' } as any),
      AssignmentModel.countDocuments({ status: 'ACTIVE' } as any),
      ChecklistModel.countDocuments({ status: 'ACTIVE' } as any),
      DocumentModel.countDocuments({ status: 'PENDING' } as any),
      LeaveModel.countDocuments({ status: 'PENDING' } as any),
    ]);

    const attendancePercentage = totalStaffForAttendance > 0
      ? Math.round((presentToday / totalStaffForAttendance) * 100) : 0;
    const avgTargetAchievement = activeTargets.length > 0
      ? Math.round(activeTargets.reduce((s: number, t: any) => s + t.percentage, 0) / activeTargets.length) : 0;
    const pendingApprovals = pendingDocuments + pendingLeaves;
    const criticalAlerts = await TicketModel.countDocuments({ priority: 'URGENT', status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any);

    return {
      totalStores, totalRegions, totalManagers, totalStaff,
      presentToday, attendancePercentage,
      monthlyTargetAchievement: avgTargetAchievement,
      pendingApprovals, openTickets, activeCourses,
      activeAssignments, activeChecklists, criticalAlerts,
    };
  }

  async getSalesTrend() {
    const months = [];
    for (let i = 5; i >= 0; i--) {
      const d = new Date();
      d.setMonth(d.getMonth() - i);
      const monthStr = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
      const targets = await TargetModel.find({ month: monthStr, targetType: 'SALES' } as any);
      const totalTarget = targets.reduce((s: number, t: any) => s + t.targetValue, 0);
      const totalAchieved = targets.reduce((s: number, t: any) => s + t.achievedValue, 0);
      months.push({ month: monthStr, target: totalTarget, achieved: totalAchieved, percentage: totalTarget > 0 ? Math.round((totalAchieved / totalTarget) * 100) : 0 });
    }
    return months;
  }

  async getAttendanceTrend() {
    const days = [];
    for (let i = 6; i >= 0; i--) {
      const d = new Date();
      d.setDate(d.getDate() - i);
      const start = new Date(d); start.setHours(0, 0, 0, 0);
      const end = new Date(d); end.setHours(23, 59, 59, 999);
      const [present, absent, late] = await Promise.all([
        AttendanceModel.countDocuments({ date: { $gte: start, $lte: end }, status: 'PRESENT' } as any),
        AttendanceModel.countDocuments({ date: { $gte: start, $lte: end }, status: 'ABSENT' } as any),
        AttendanceModel.countDocuments({ date: { $gte: start, $lte: end }, status: 'LATE' } as any),
      ]);
      days.push({ date: start.toISOString().split('T')[0], present, absent, late });
    }
    return days;
  }

  async getRegionPerformance() {
    const regions = await RegionModel.find({ status: 'ACTIVE' } as any);
    return Promise.all(regions.map(async (r: any) => {
      const storeCount = await StoreModel.countDocuments({ region: r.regionName } as any);
      const targets = await TargetModel.find({ region: r.regionName, status: 'ACTIVE' } as any);
      const avgAchievement = targets.length > 0
        ? Math.round(targets.reduce((s: number, t: any) => s + t.percentage, 0) / targets.length) : 0;
      return { region: r.regionName, zone: r.zone, storeCount, avgTargetAchievement: avgAchievement };
    }));
  }

  async getStorePerformance() {
    const stores = await StoreModel.find({ status: 'ACTIVE' } as any).limit(10);
    return Promise.all(stores.map(async (s: any) => {
      const target = await TargetModel.findOne({ storeId: s._id } as any).sort({ createdAt: -1 });
      const openTickets = await TicketModel.countDocuments({ storeId: s._id, status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any);
      return { storeId: s._id, storeName: s.storeName, storeCode: s.storeCode, city: s.city, region: s.region, targetAchievement: (target as any)?.percentage || 0, openTickets };
    }));
  }

  async getLearningSummary() {
    const { QuizAttemptModel } = await import('../quizzes/quiz.model');
    const [activeCourses, totalAttempts, passed] = await Promise.all([
      CourseModel.countDocuments({ status: 'ACTIVE' } as any),
      QuizAttemptModel.countDocuments(),
      QuizAttemptModel.countDocuments({ passed: true } as any),
    ]);
    return { activeCourses, totalAttempts, passed, failed: totalAttempts - passed, passRate: totalAttempts > 0 ? Math.round((passed / totalAttempts) * 100) : 0 };
  }

  async getTicketSummary() {
    const [open, inProgress, resolved, closed, urgent] = await Promise.all([
      TicketModel.countDocuments({ status: 'OPEN' } as any),
      TicketModel.countDocuments({ status: 'IN_PROGRESS' } as any),
      TicketModel.countDocuments({ status: 'RESOLVED' } as any),
      TicketModel.countDocuments({ status: 'CLOSED' } as any),
      TicketModel.countDocuments({ priority: 'URGENT', status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any),
    ]);
    return { open, inProgress, resolved, closed, urgent, total: open + inProgress + resolved + closed };
  }

  async getAlertsSummary() {
    const [urgentTickets, pendingCorrections, pendingLeaves, totalStores] = await Promise.all([
      TicketModel.find({ priority: 'URGENT', status: 'OPEN' } as any).limit(5).populate('storeId', 'storeName').select('title ticketType storeId createdAt'),
      AttendanceModel.countDocuments({ correctionStatus: 'PENDING' } as any),
      LeaveModel.countDocuments({ status: 'PENDING' } as any),
      StoreModel.countDocuments({ status: 'ACTIVE' } as any),
    ]);
    return { urgentTickets, pendingCorrections, pendingLeaves, totalStores };
  }
}

export const adminDashboardService = new AdminDashboardService();
