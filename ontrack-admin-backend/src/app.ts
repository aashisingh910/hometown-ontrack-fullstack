import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import compression from 'compression';
import swaggerUi from 'swagger-ui-express';

import { corsOptions } from './config/cors';
import { swaggerSpec } from './config/swagger';
import { errorMiddleware } from './common/middleware/error.middleware';
import { globalRateLimiter } from './common/middleware/rate-limit.middleware';
import { authMiddleware } from './common/middleware/auth.middleware';
import { adminMiddleware } from './common/middleware/admin.middleware';
import { env } from './config/env';

// Routes
import authRoutes from './modules/auth/auth.routes';
import dashboardRoutes from './modules/admin-dashboard/admin-dashboard.routes';
import storeRoutes from './modules/stores/store.routes';
import regionRoutes from './modules/regions/region.routes';
import userRoutes, { managerRouter, staffRouter, employeeRouter } from './modules/users/user.routes';
import attendanceRoutes from './modules/attendance/attendance.routes';
import leaveRoutes from './modules/leaves/leave.routes';
import targetRoutes from './modules/targets/target.routes';
import courseRoutes from './modules/courses/course.routes';
import quizRoutes from './modules/quizzes/quiz.routes';
import assignmentRoutes, { submissionRouter } from './modules/assignments/assignment.routes';
import checklistRoutes from './modules/checklists/checklist.routes';
import announcementRoutes from './modules/announcements/announcement.routes';
import noticeRoutes from './modules/notices/notice.routes';
import notificationRoutes from './modules/notifications/notification.routes';
import ticketRoutes from './modules/tickets/ticket.routes';
import documentRoutes from './modules/documents/document.routes';
import rewardRoutes from './modules/rewards/reward.routes';
import certificateRoutes from './modules/certificates/certificate.routes';
import reportRoutes from './modules/reports/report.routes';
import auditLogRoutes from './modules/audit-logs/audit-log.routes';
import settingRoutes from './modules/settings/setting.routes';
import storeConversionRoutes from './modules/store-conversions/store-conversion.routes';
import incentiveRoutes from './modules/incentives/incentive.routes';
import { adminTeamsRouter, managerTeamRouter } from './modules/teams/teams.routes';

const app = express();

// Security & utils
app.use(helmet());
app.use(cors(corsOptions));
app.use(compression());
app.use(morgan(env.NODE_ENV === 'production' ? 'combined' : 'dev'));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));
app.use(globalRateLimiter);

// Swagger docs
app.use('/api-docs', swaggerUi.serve, swaggerUi.setup(swaggerSpec, {
  customSiteTitle: 'ON TRACK Admin API',
  customCss: '.swagger-ui .topbar { background-color: #1a1a2e; }',
}));

// Health check
app.get('/health', (_req, res) => {
  res.json({ success: true, message: 'ON TRACK Admin API is running', env: env.NODE_ENV, timestamp: new Date() });
});
// Health check alias under the API prefix (used by the frontend admin panel)
app.get('/api/v1/health', (_req, res) => {
  res.json({ success: true, data: { status: 'ok', message: 'ON TRACK Admin API is running' } });
});

// Auth routes (no admin guard)
app.use('/api/v1/auth', authRoutes);

// Admin guard middleware for all /api/v1/admin routes
app.use('/api/v1/admin', authMiddleware, adminMiddleware);

// Admin routes
app.use('/api/v1/admin/dashboard', dashboardRoutes);
app.use('/api/v1/admin/stores', storeRoutes);
app.use('/api/v1/admin/regions', regionRoutes);
app.use('/api/v1/admin/users', userRoutes);
app.use('/api/v1/admin/managers', managerRouter);
app.use('/api/v1/admin/staff', staffRouter);
app.use('/api/v1/admin/employees', employeeRouter);
app.use('/api/v1/admin/attendance', attendanceRoutes);
app.use('/api/v1/admin/leaves', leaveRoutes);
app.use('/api/v1/admin/targets', targetRoutes);
app.use('/api/v1/admin/courses', courseRoutes);
app.use('/api/v1/admin/quizzes', quizRoutes);
app.use('/api/v1/admin/assignments', assignmentRoutes);
app.use('/api/v1/admin/assignment-submissions', submissionRouter);
app.use('/api/v1/admin/checklists', checklistRoutes);
app.use('/api/v1/admin/announcements', announcementRoutes);
app.use('/api/v1/admin/notices', noticeRoutes);
app.use('/api/v1/admin/notifications', notificationRoutes);
app.use('/api/v1/admin/tickets', ticketRoutes);
app.use('/api/v1/admin/documents', documentRoutes);
app.use('/api/v1/admin/rewards', rewardRoutes);
app.use('/api/v1/admin/certificates', certificateRoutes);
app.use('/api/v1/admin/reports', reportRoutes);
app.use('/api/v1/admin/audit-logs', auditLogRoutes);
app.use('/api/v1/admin/settings', settingRoutes);
app.use('/api/v1/admin/store-conversions', storeConversionRoutes);
app.use('/api/v1/admin/incentives', incentiveRoutes);
app.use('/api/v1/admin/teams', adminTeamsRouter);
app.use('/api/v1/manager/team', managerTeamRouter);

// Command centre (aggregate view — stub for now)
// app.get('/api/v1/admin/command-center', authMiddleware, adminMiddleware, (_req, res) => {
//   res.json({ success: true, data: {} });
// });

// 404 handler
app.use((_req, res) => {
  res.status(404).json({ success: false, message: 'Route not found' });
});

// Global error handler
app.use(errorMiddleware);

export default app;
