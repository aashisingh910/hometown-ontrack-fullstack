import { Router } from 'express';
import { getDocuments, getPendingDocuments, getDocument, approveDocument, rejectDocument } from './document.controller';

const router = Router();
router.get('/', getDocuments);
router.get('/pending', getPendingDocuments);
router.get('/:id', getDocument);
router.put('/:id/approve', approveDocument);
router.put('/:id/reject', rejectDocument);
export default router;
