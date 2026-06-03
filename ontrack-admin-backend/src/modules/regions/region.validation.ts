import { z } from 'zod';

export const createRegionSchema = z.object({
  regionName: z.string().min(1),
  zone: z.string().min(1),
  stateList: z.array(z.string()).optional(),
  regionalManagerName: z.string().optional(),
  regionalManagerEmail: z.string().email().optional(),
  status: z.enum(['ACTIVE', 'INACTIVE']).optional(),
});

export const updateRegionSchema = createRegionSchema.partial();
