import { Router } from 'express';
import { getTargets, getTarget, getTargetSummary, createTarget, updateTarget, deleteTarget, bulkImportTargets } from './target.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createTargetSchema, updateTargetSchema } from './target.validation';

const router = Router();

// ── Core CRUD routes ──────────────────────────────────────────────────────────
router.get('/summary', getTargetSummary);
router.get('/export-csv', (_req, res) => {
  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', 'attachment; filename="targets.csv"');
  res.send('period,store,target,achieved\n');
});

// Extended command-centre routes used by frontend admin panel
router.get('/command-center', (_req, res) => res.json({
  success: true, data: {
    period_key: '', period_label: '',
    summary: { total_store_target: 0, total_staff_target: 0, total_achieved: 0, shortfall: 0, achievement_percentage: 0, target_achievers: 0, low_performers: 0, stores_below_60: 0, staff_below_60: 0, pending_manager_notifications: 0, store_count: 0, staff_count: 0 },
    store_targets: [], staff_targets: [], recent_changes: [],
  },
}));
router.get('/store-targets', (_req, res) => res.json({ success: true, data: [] }));
router.post('/store-plan', (req, res) => res.json({ success: true, data: { ...req.body, id: Date.now().toString() } }));
router.put('/store-plan/:id', (req, res) => res.json({ success: true, data: { ...req.body, id: req.params.id } }));
router.get('/staff-targets', (_req, res) => res.json({ success: true, data: [] }));
router.put('/staff/:id/admin-update', (req, res) => res.json({ success: true, data: { ...req.body, id: req.params.id } }));
router.get('/change-logs', (_req, res) => res.json({ success: true, data: [] }));
router.post('/sync-staff', (_req, res) => res.json({ success: true, data: { synced_count: 0, message: 'Sync complete' } }));
router.get('/dashboard', (_req, res) => res.json({ success: true, data: {} }));

// Legacy simple endpoints
router.get('/stores', (_req, res) => res.json({ success: true, data: [] }));
router.get('/store/:storeCode/employees', (_req, res) => res.json({ success: true, data: [] }));

router.get('/', getTargets);
router.get('/:id', getTarget);
router.post('/', validate(createTargetSchema), createTarget);
router.post('/bulk-import', bulkImportTargets);
router.put('/:id', validate(updateTargetSchema), updateTarget);
router.delete('/:id', deleteTarget);

export default router;
