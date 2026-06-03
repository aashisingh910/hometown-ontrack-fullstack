import { Router } from 'express';

const router = Router();

router.get('/', (_req, res) => res.json({ success: true, data: { notifications: [] } }));
router.post('/:id/read', (req, res) => res.json({ success: true, data: { id: req.params.id, read: true } }));
router.post('/mark-all-read', (_req, res) => res.json({ success: true, data: { message: 'All notifications marked as read' } }));

export default router;
