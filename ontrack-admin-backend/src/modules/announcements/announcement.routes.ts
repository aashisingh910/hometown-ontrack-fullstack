import { Router } from 'express';
import { getAnnouncements, getAnnouncement, createAnnouncement, updateAnnouncement, deleteAnnouncement, getReadStatus } from './announcement.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createAnnouncementSchema, updateAnnouncementSchema } from './announcement.validation';

const router = Router();
router.get('/', getAnnouncements);
router.get('/:id', getAnnouncement);
router.post('/', validate(createAnnouncementSchema), createAnnouncement);
router.put('/:id', validate(updateAnnouncementSchema), updateAnnouncement);
router.delete('/:id', deleteAnnouncement);
router.get('/:id/read-status', getReadStatus);
export default router;
