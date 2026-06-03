import { Router } from 'express';
import { getAssignments, getAssignment, createAssignment, updateAssignment, deleteAssignment, assignAssignment, getSubmissions, approveSubmission, rejectSubmission } from './assignment.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createAssignmentSchema, updateAssignmentSchema } from './assignment.validation';

const router = Router();
router.get('/', getAssignments);
router.get('/:id', getAssignment);
router.post('/', validate(createAssignmentSchema), createAssignment);
router.put('/:id', validate(updateAssignmentSchema), updateAssignment);
router.delete('/:id', deleteAssignment);
router.post('/:id/assign', assignAssignment);
export default router;

export const submissionRouter = Router();
submissionRouter.get('/', getSubmissions);
submissionRouter.put('/:id/approve', approveSubmission);
submissionRouter.put('/:id/reject', rejectSubmission);
