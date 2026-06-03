import { Router } from 'express';

const router = Router();

router.get('/command-center', (_req, res) => res.json({
  success: true, data: {
    period_key: '', summary: { total_incentive_pool: 0, total_disbursed: 0, pending_approval: 0, staff_count: 0 },
    store_wise: [], staff_list: [],
  },
}));
router.get('/stores', (_req, res) => res.json({ success: true, data: [] }));
router.get('/stores/:storeCode', (req, res) => res.json({ success: true, data: { store_code: req.params.storeCode, staff: [] } }));
router.get('/staff-list', (_req, res) => res.json({ success: true, data: [] }));
router.get('/payout-requests', (_req, res) => res.json({ success: true, data: [] }));
router.get('/dream-goals', (_req, res) => res.json({ success: true, data: [] }));
router.get('/history', (_req, res) => res.json({ success: true, data: [] }));
router.get('/change-logs', (_req, res) => res.json({ success: true, data: [] }));
router.get('/rules', (_req, res) => res.json({ success: true, data: [] }));
router.get('/export-csv', (_req, res) => {
  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', 'attachment; filename="incentives.csv"');
  res.send('period,employee,amount\n');
});
router.get('/', (_req, res) => res.json({ success: true, data: [] }));
router.put('/:id', (req, res) => res.json({ success: true, data: { ...req.body, id: req.params.id } }));
router.post('/:id/approve', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'approved' } }));
router.post('/:id/reject', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'rejected' } }));
router.post('/:id/mark-paid', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'paid' } }));
router.post('/payout-requests/:id/approve', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'approved' } }));
router.post('/payout-requests/:id/reject', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'rejected' } }));
router.post('/payout-requests/:id/mark-paid', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'paid' } }));

export default router;
