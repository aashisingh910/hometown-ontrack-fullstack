import { Router } from 'express';
import { getTickets, getTicket, getTicketSummary, assignTicket, updateTicketStatus, addComment } from './ticket.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { updateTicketStatusSchema, assignTicketSchema, addCommentSchema } from './ticket.validation';

const router = Router();
router.get('/', getTickets);
router.get('/summary', getTicketSummary);
router.get('/:id', getTicket);
router.put('/:id/assign', validate(assignTicketSchema), assignTicket);
router.put('/:id/status', validate(updateTicketStatusSchema), updateTicketStatus);
router.post('/:id/comments', validate(addCommentSchema), addComment);
export default router;
