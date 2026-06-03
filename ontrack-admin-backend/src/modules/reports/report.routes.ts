import { Router } from 'express';
import { getAttendanceReport, getStorePerformanceReport, getStaffPerformanceReport, getLearningReport, getTargetsReport, getTicketsReport, getChecklistsReport, exportReport } from './report.controller';

const router = Router();

// Extended routes used by the frontend admin panel
router.get('/types', (_req, res) => res.json({
  success: true,
  data: {
    report_types: [
      { report_type: 'attendance', title: 'Attendance Report', description: 'Daily/monthly attendance summary' },
      { report_type: 'store_performance', title: 'Store Performance Report', description: 'Store-wise KPI breakdown' },
      { report_type: 'staff_performance', title: 'Staff Performance Report', description: 'Individual staff metrics' },
      { report_type: 'learning', title: 'Learning Report', description: 'Course completion and quiz scores' },
      { report_type: 'targets', title: 'Targets Report', description: 'Target vs achievement analysis' },
    ],
  },
}));
router.post('/generate', (req, res) => res.json({ success: true, data: { job_id: Date.now().toString(), status: 'queued', message: 'Report generation started' } }));
router.get('/downloads', (_req, res) => res.json({ success: true, data: [] }));
router.get('/summary', (_req, res) => res.json({ success: true, data: { total_reports: 0, pending: 0, completed: 0 } }));

router.get('/attendance', getAttendanceReport);
router.get('/store-performance', getStorePerformanceReport);
router.get('/staff-performance', getStaffPerformanceReport);
router.get('/learning', getLearningReport);
router.get('/targets', getTargetsReport);
router.get('/tickets', getTicketsReport);
router.get('/checklists', getChecklistsReport);
router.get('/export', exportReport);

export default router;
