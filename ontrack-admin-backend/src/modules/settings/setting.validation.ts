import { z } from 'zod';

export const updateSettingSchema = z.object({
  companyName: z.string().optional(),
  appName: z.string().optional(),
  defaultGeofenceRadiusMeters: z.number().optional(),
  attendanceLateThresholdMinutes: z.number().optional(),
  workingHours: z.object({ start: z.string(), end: z.string() }).optional(),
  weeklyOffRules: z.array(z.string()).optional(),
  notificationPreferences: z.record(z.string(), z.boolean()).optional(),
  rolePermissions: z.record(z.string(), z.array(z.string())).optional(),
});
