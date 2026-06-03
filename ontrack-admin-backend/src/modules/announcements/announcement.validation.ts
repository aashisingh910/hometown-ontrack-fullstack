import { z } from 'zod';

export const createAnnouncementSchema = z.object({
  title: z.string().min(1),
  description: z.string().min(1),
  type: z.enum(['NEW_OFFER','FESTIVE_CAMPAIGN','PRICE_UPDATE','POLICY_UPDATE','TRAINING_REMINDER','STORE_AUDIT','NEW_PRODUCT','URGENT_COMPLIANCE']),
  priority: z.enum(['LOW','MEDIUM','HIGH','URGENT']).optional(),
  attachmentUrl: z.string().optional(),
  targetRole: z.string().optional(),
  targetStoreIds: z.array(z.string()).optional(),
  targetRegion: z.string().optional(),
});
export const updateAnnouncementSchema = createAnnouncementSchema.partial();
