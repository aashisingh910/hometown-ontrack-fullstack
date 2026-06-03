import { z } from 'zod';

export const updateTicketStatusSchema = z.object({
  status: z.enum(['OPEN','IN_PROGRESS','RESOLVED','CLOSED']),
  remarks: z.string().optional(),
});

export const assignTicketSchema = z.object({
  assignedTo: z.string().min(1),
});

export const addCommentSchema = z.object({
  message: z.string().min(1),
});
