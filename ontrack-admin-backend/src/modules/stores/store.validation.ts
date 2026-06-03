import { z } from 'zod';

export const createStoreSchema = z.object({
  storeCode: z.string().min(1),
  storeName: z.string().min(1),
  city: z.string().min(1),
  state: z.string().min(1),
  region: z.string().min(1),
  zone: z.string().min(1),
  address: z.string().min(1),
  latitude: z.number().optional(),
  longitude: z.number().optional(),
  geofenceRadiusMeters: z.number().optional(),
  managerId: z.string().optional(),
  openingTime: z.string().optional(),
  closingTime: z.string().optional(),
  status: z.enum(['ACTIVE', 'INACTIVE']).optional(),
});

export const updateStoreSchema = createStoreSchema.partial();
