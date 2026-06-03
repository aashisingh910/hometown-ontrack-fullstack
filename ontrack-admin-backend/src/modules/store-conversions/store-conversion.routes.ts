import { Router } from 'express';

const router = Router();

router.get('/summary', (_req, res) => res.json({ success: true, data: { total_stores: 0, avg_conversion_pct: 0 } }));
router.get('/zone-summary', (_req, res) => res.json({ success: true, data: [] }));
router.get('/categories/:storeCode', (req, res) => res.json({
  success: true, data: {
    store_code: req.params.storeCode, store_name: '', city: '', period_key: '',
    total_leads: 0, total_converted: 0, total_conversion_pct: 0, top_category: null, categories: [],
  },
}));
router.get('/', (_req, res) => res.json({ success: true, data: [] }));
router.post('/', (req, res) => res.json({ success: true, data: { ...req.body, id: Date.now().toString() } }));
router.put('/:id', (req, res) => res.json({ success: true, data: { ...req.body, id: req.params.id } }));

export default router;
