import mongoose, { Document, Schema } from 'mongoose';

export interface ISetting extends Document {
  companyName: string;
  appName: string;
  defaultGeofenceRadiusMeters: number;
  attendanceLateThresholdMinutes: number;
  workingHours: { start: string; end: string };
  weeklyOffRules: string[];
  notificationPreferences: Record<string, boolean>;
  rolePermissions: Record<string, string[]>;
  createdAt: Date;
  updatedAt: Date;
}

const SettingSchema = new Schema<ISetting>(
  {
    companyName: { type: String, default: 'HomeTown' },
    appName: { type: String, default: 'ON TRACK' },
    defaultGeofenceRadiusMeters: { type: Number, default: 200 },
    attendanceLateThresholdMinutes: { type: Number, default: 15 },
    workingHours: {
      start: { type: String, default: '09:00' },
      end: { type: String, default: '21:00' },
    },
    weeklyOffRules: [{ type: String }],
    notificationPreferences: { type: Map, of: Boolean, default: {} },
    rolePermissions: { type: Map, of: [String], default: {} },
  },
  { timestamps: true }
);

export const SettingModel = mongoose.model<ISetting>('Setting', SettingSchema);
