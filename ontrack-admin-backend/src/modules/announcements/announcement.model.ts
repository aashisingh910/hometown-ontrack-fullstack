import mongoose, { Document, Schema } from 'mongoose';
import { Priority } from '../../common/constants/status';

export interface IAnnouncement extends Document {
  title: string;
  description: string;
  type: string;
  priority: Priority;
  attachmentUrl?: string;
  targetRole?: string;
  targetStoreIds: mongoose.Types.ObjectId[];
  targetRegion?: string;
  createdBy: mongoose.Types.ObjectId;
  readBy: mongoose.Types.ObjectId[];
  createdAt: Date;
  updatedAt: Date;
}

const AnnouncementSchema = new Schema<IAnnouncement>(
  {
    title: { type: String, required: true, trim: true },
    description: { type: String, required: true },
    type: {
      type: String,
      required: true,
      enum: ['NEW_OFFER', 'FESTIVE_CAMPAIGN', 'PRICE_UPDATE', 'POLICY_UPDATE', 'TRAINING_REMINDER', 'STORE_AUDIT', 'NEW_PRODUCT', 'URGENT_COMPLIANCE'],
    },
    priority: { type: String, enum: Object.values(Priority), default: Priority.MEDIUM },
    attachmentUrl: String,
    targetRole: String,
    targetStoreIds: [{ type: Schema.Types.ObjectId, ref: 'Store' }],
    targetRegion: String,
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    readBy: [{ type: Schema.Types.ObjectId, ref: 'User' }],
  },
  { timestamps: true }
);

export const AnnouncementModel = mongoose.model<IAnnouncement>('Announcement', AnnouncementSchema);
