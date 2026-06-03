import { Router } from 'express';
import { getAnnouncements, getAnnouncement, createAnnouncement, updateAnnouncement, deleteAnnouncement } from '../announcements/announcement.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createAnnouncementSchema, updateAnnouncementSchema } from '../announcements/announcement.validation';

// /admin/notices is an alias for /admin/announcements used by the frontend
const router = Router();

router.get('/stats/summary', (_req, res) => res.json({ success: true, data: { total: 0, active: 0, archived: 0, draft: 0 } }));
router.get('/', getAnnouncements);
router.get('/:id', getAnnouncement);
router.post('/', validate(createAnnouncementSchema), createAnnouncement);
router.put('/:id', validate(updateAnnouncementSchema), updateAnnouncement);
router.delete('/:id', deleteAnnouncement);
router.post('/:id/publish', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'published' } }));
router.post('/:id/archive', (req, res) => res.json({ success: true, data: { id: req.params.id, status: 'archived' } }));

export default router;
