import { AttendanceModel } from '../attendance/attendance.model';
import { UserModel } from '../users/user.model';
import { StoreModel } from '../stores/store.model';
import { TargetModel } from '../targets/target.model';
import { TicketModel } from '../tickets/ticket.model';
import { ChecklistSubmissionModel } from '../checklists/checklist.model';
import { CourseModel } from '../courses/course.model';
import { QuizAttemptModel } from '../quizzes/quiz.model';

interface ReportFilter {
  dateFrom?: string;
  dateTo?: string;
  storeId?: string;
  region?: string;
  role?: string;
  status?: string;
}

export class ReportService {
  private buildDateFilter(dateFrom?: string, dateTo?: string) {
    if (!dateFrom && !dateTo) return {};
    const f: Record<string, Date> = {};
    if (dateFrom) f.$gte = new Date(dateFrom);
    if (dateTo) f.$lte = new Date(dateTo);
    return f;
  }

  async getAttendanceReport(filter: ReportFilter) {
    const match: Record<string, unknown> = {};
    const dateFilter = this.buildDateFilter(filter.dateFrom, filter.dateTo);
    if (Object.keys(dateFilter).length) match.date = dateFilter;
    if (filter.storeId) match.storeId = filter.storeId;
    const stats = await AttendanceModel.aggregate([
      { $match: match },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]);
    const total = await AttendanceModel.countDocuments(match);
    const summary: Record<string, number> = {};
    stats.forEach((s: { _id: string; count: number }) => { summary[s._id] = s.count; });
    return { total, summary, filter };
  }

  async getStorePerformanceReport(filter: ReportFilter) {
    const storeFilter: Record<string, unknown> = { status: 'ACTIVE' } as any;
    if (filter.region) storeFilter.region = filter.region;
    const stores = await StoreModel.find(storeFilter).select('storeName storeCode region city');
    const results = await Promise.all(
      stores.slice(0, 20).map(async (store) => {
        const [staffCount, target, openTickets] = await Promise.all([
          UserModel.countDocuments({ storeId: store._id, status: 'ACTIVE', role: 'STAFF' } as any),
          TargetModel.findOne({ storeId: store._id }).sort({ createdAt: -1 }),
          TicketModel.countDocuments({ storeId: store._id, status: { $in: ['OPEN', 'IN_PROGRESS'] } } as any),
        ]);
        return {
          storeId: store._id, storeName: store.storeName, storeCode: store.storeCode,
          region: store.region, city: store.city, staffCount,
          targetAchievement: target?.percentage || 0, openTickets,
        };
      })
    );
    return { data: results, total: stores.length, filter };
  }

  async getStaffPerformanceReport(filter: ReportFilter) {
    const userFilter: Record<string, unknown> = { role: filter.role || 'STAFF', status: 'ACTIVE' } as any;
    if (filter.storeId) userFilter.storeId = filter.storeId;
    const users = await UserModel.find(userFilter as any)
      .select('fullName employeeCode designation storeId')
      .populate('storeId', 'storeName')
      .limit(50);
    return { data: users, total: users.length, filter };
  }

  async getLearningReport(filter: ReportFilter) {
    const totalCourses = await CourseModel.countDocuments({ status: 'ACTIVE' } as any);
    const totalAttempts = await QuizAttemptModel.countDocuments();
    const passedAttempts = await QuizAttemptModel.countDocuments({ passed: true });
    return {
      totalCourses, totalAttempts, passedAttempts,
      passRate: totalAttempts > 0 ? Math.round((passedAttempts / totalAttempts) * 100) : 0,
      filter,
    };
  }

  async getTargetsReport(filter: ReportFilter) {
    const match: Record<string, unknown> = {};
    if (filter.storeId) match.storeId = filter.storeId;
    if (filter.region) match.region = filter.region;
    if (filter.status) match.status = filter.status;
    const stats = await TargetModel.aggregate([
      { $match: match },
      { $group: { _id: '$targetType', avgPercentage: { $avg: '$percentage' }, count: { $sum: 1 } } },
    ]);
    return { data: stats, filter };
  }

  async getTicketsReport(filter: ReportFilter) {
    const match: Record<string, unknown> = {};
    if (filter.storeId) match.storeId = filter.storeId;
    const dateFilter = this.buildDateFilter(filter.dateFrom, filter.dateTo);
    if (Object.keys(dateFilter).length) match.createdAt = dateFilter;
    const stats = await TicketModel.aggregate([
      { $match: match },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]);
    const byType = await TicketModel.aggregate([
      { $match: match },
      { $group: { _id: '$ticketType', count: { $sum: 1 } } },
    ]);
    const summary: Record<string, number> = {};
    stats.forEach((s: { _id: string; count: number }) => { summary[s._id] = s.count; });
    return { summary, byType, filter };
  }

  async getChecklistsReport(filter: ReportFilter) {
    const match: Record<string, unknown> = {};
    if (filter.storeId) match.storeId = filter.storeId;
    const total = await ChecklistSubmissionModel.countDocuments(match);
    const byStore = await ChecklistSubmissionModel.aggregate([
      { $match: match },
      { $group: { _id: '$storeId', count: { $sum: 1 } } },
      { $limit: 20 },
    ]);
    return { total, byStore, filter };
  }
}
export const reportService = new ReportService();
