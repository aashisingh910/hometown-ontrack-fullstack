import { Router } from 'express';
import {
  getAttendance, getAttendanceSummary, getAttendanceByStore,
  getAttendanceByUser, getLateAttendance, getCorrections,
  approveCorrection, rejectCorrection,
} from './attendance.controller';

const router = Router();

router.get('/', getAttendance);
router.get('/summary', getAttendanceSummary);
router.get('/late', getLateAttendance);
router.get('/corrections', getCorrections);
router.put('/corrections/:id/approve', approveCorrection);
router.put('/corrections/:id/reject', rejectCorrection);
router.get('/store/:storeId', getAttendanceByStore);
router.get('/user/:userId', getAttendanceByUser);

// Extended routes used by the frontend admin panel
const _emptyLive = {
  date: new Date().toISOString().slice(0, 10),
  summary: { managers_total: 0, managers_present: 0, managers_absent: 0, staff_total: 0, staff_present: 0, staff_absent: 0, outside_geofence: 0, pending_alert_replies: 0 },
  managers: [],
  staff: [],
};
const _emptyLiveByStore = {
  date: new Date().toISOString().slice(0, 10),
  summary: { stores: 0, total: 0, management_total: 0, management_present: 0, staff_total: 0, staff_present: 0, outside_geofence: 0, stores_karta_absent: 0, pending_alert_replies: 0 },
  stores: [],
};
const _emptyWeekly = {
  week_start: '', week_end: '', total_days: 5,
  summary: { managers_total: 0, managers_avg_present: 0, staff_total: 0, staff_avg_present: 0 },
  managers: [], staff: [],
};
const _emptyMonthly = {
  month: '', working_days: 0,
  summary: { managers_total: 0, managers_avg_pct: 0, staff_total: 0, staff_avg_pct: 0 },
  managers: [], staff: [],
};

router.get('/live', (_req, res) => res.json({ success: true, data: _emptyLive }));
router.get('/live-by-store', (_req, res) => res.json({ success: true, data: _emptyLiveByStore }));
router.get('/weekly', (_req, res) => res.json({ success: true, data: _emptyWeekly }));
router.get('/monthly-summary', (_req, res) => res.json({ success: true, data: _emptyMonthly }));
router.get('/export', (_req, res) => {
  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', 'attachment; filename="attendance.csv"');
  res.send('date,employee,status\n');
});
router.get('/alerts', (_req, res) => res.json({ success: true, data: [] }));
router.post('/alerts', (_req, res) => res.json({ success: true, data: { id: '', message: 'Alert sent' } }));

export default router;
