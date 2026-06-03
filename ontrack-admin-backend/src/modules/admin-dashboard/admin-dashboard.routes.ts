import { Router } from 'express';
import { getKPIs, getSalesTrend, getAttendanceTrend, getRegionPerformance, getStorePerformance, getLearningSummary, getTicketSummary, getAlertsSummary } from './admin-dashboard.controller';

const router = Router();

router.get('/kpis', getKPIs);
router.get('/sales-trend', getSalesTrend);
router.get('/attendance-trend', getAttendanceTrend);
router.get('/region-performance', getRegionPerformance);
router.get('/store-performance', getStorePerformance);
router.get('/learning-summary', getLearningSummary);
router.get('/ticket-summary', getTicketSummary);
router.get('/alerts-summary', getAlertsSummary);

// Aliases used by the frontend admin panel
router.get('/dept-performance', (_req, res) => res.json({ success: true, data: [] }));
router.get('/leads-trend', (_req, res) => res.json({ success: true, data: [] }));
router.get('/zone-mix', (_req, res) => res.json({ success: true, data: [] }));

export default router;
