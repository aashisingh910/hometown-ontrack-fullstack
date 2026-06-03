import { Router } from 'express';
import { getChecklists, getChecklist, createChecklist, updateChecklist, deleteChecklist, assignChecklist, getAllSubmissions, getChecklistSubmissions } from './checklist.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createChecklistSchema, updateChecklistSchema } from './checklist.validation';

const router = Router();

// Template aliases used by the frontend (maps to core checklists)
router.get('/templates', getChecklists);
router.post('/templates', validate(createChecklistSchema), createChecklist);
router.get('/past-completions', (_req, res) => res.json({ success: true, data: [] }));

router.get('/submissions', getAllSubmissions);
router.get('/', getChecklists);
router.get('/:id', getChecklist);
router.post('/', validate(createChecklistSchema), createChecklist);
router.put('/:id', validate(updateChecklistSchema), updateChecklist);
router.delete('/:id', deleteChecklist);
router.post('/:id/assign', assignChecklist);
router.get('/:id/submissions', getChecklistSubmissions);

export default router;
