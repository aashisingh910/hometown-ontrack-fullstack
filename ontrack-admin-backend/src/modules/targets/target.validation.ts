import { z } from 'zod';

export const createTargetSchema = z.object({
  title: z.string().min(1),
  targetType: z.enum(['SALES', 'CONVERSION', 'LEARNING', 'ATTENDANCE', 'CUSTOMER_FOLLOWUP']),
  assignedToRole: z.string().optional(),
  assignedToUserId: z.string().optional(),
  storeId: z.string().optional(),
  region: z.string().optional(),
  month: z.string().min(1),
  targetValue: z.number().min(0),
  achievedValue: z.number().optional(),
  status: z.enum(['ACTIVE', 'COMPLETED', 'MISSED']).optional(),
});

export const updateTargetSchema = createTargetSchema.partial();
