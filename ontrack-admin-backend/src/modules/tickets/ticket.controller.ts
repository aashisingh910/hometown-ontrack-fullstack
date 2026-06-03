import { Request, Response } from 'express';
import { ticketService } from './ticket.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';

export const getTickets = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Tickets fetched', await ticketService.getAll(req));
});
export const getTicket = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Ticket fetched', await ticketService.getById(String(req.params.id)));
});
export const getTicketSummary = asyncHandler(async (req: Request, res: Response) => {
  return successResponse(res, 'Ticket summary fetched', await ticketService.getSummary(req));
});
export const assignTicket = asyncHandler(async (req: Request, res: Response) => {
  const t = await ticketService.assign(String(req.params.id), req.body.assignedTo);
  await createAuditLog(req, 'ASSIGN_TICKET', 'TICKETS', String(req.params.id));
  return successResponse(res, 'Ticket assigned', t);
});
export const updateTicketStatus = asyncHandler(async (req: Request, res: Response) => {
  const t = await ticketService.updateStatus(String(req.params.id), req.body.status);
  await createAuditLog(req, 'UPDATE_TICKET_STATUS', 'TICKETS', String(req.params.id), null, { status: req.body.status });
  return successResponse(res, 'Ticket status updated', t);
});
export const addComment = asyncHandler(async (req: Request, res: Response) => {
  const t = await ticketService.addComment(String(req.params.id), req.user!.userId, req.body.message);
  return successResponse(res, 'Comment added', t);
});
