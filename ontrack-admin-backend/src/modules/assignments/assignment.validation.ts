import { z } from 'zod';

export const createAssignmentSchema = z.object({
  title: z.string().min(1),
  description: z.string().optional(),
  assignedToUserIds: z.array(z.string()).optional(),
  assignedStoreIds: z.array(z.string()).optional(),
  assignedRole: z.string().optional(),
  dueDate: z.string().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'CLOSED']).optional(),
});

export const updateAssignmentSchema = createAssignmentSchema.partial();
