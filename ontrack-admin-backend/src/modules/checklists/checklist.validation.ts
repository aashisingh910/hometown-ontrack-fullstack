import { z } from 'zod';

export const createChecklistSchema = z.object({
  title: z.string().min(1),
  checklistType: z.enum(['STORE_OPENING','STORE_CLOSING','DISPLAY_CLEANLINESS','CUSTOMER_FOLLOWUP','LIGHTING_DECOR','FESTIVE_SETUP','SAFETY']),
  description: z.string().optional(),
  items: z.array(z.object({ title: z.string(), description: z.string().optional(), required: z.boolean().optional() })).optional(),
  assignedStoreIds: z.array(z.string()).optional(),
  assignedRole: z.string().optional(),
  assignedUserIds: z.array(z.string()).optional(),
  dueDate: z.string().optional(),
  status: z.enum(['DRAFT','ACTIVE','CLOSED']).optional(),
});
export const updateChecklistSchema = createChecklistSchema.partial();
