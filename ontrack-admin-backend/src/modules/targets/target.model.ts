import mongoose, { Document, Schema } from 'mongoose';
import { TargetStatus } from '../../common/constants/status';

export interface ITarget extends Document {
  title: string;
  targetType: string;
  assignedToRole?: string;
  assignedToUserId?: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;
  region?: string;
  month: string;
  targetValue: number;
  achievedValue: number;
  percentage: number;
  status: TargetStatus;
  createdBy: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

const TargetSchema = new Schema<ITarget>(
  {
    title: { type: String, required: true, trim: true },
    targetType: { type: String, required: true, enum: ['SALES', 'CONVERSION', 'LEARNING', 'ATTENDANCE', 'CUSTOMER_FOLLOWUP'] },
    assignedToRole: String,
    assignedToUserId: { type: Schema.Types.ObjectId, ref: 'User' },
    storeId: { type: Schema.Types.ObjectId, ref: 'Store' },
    region: String,
    month: { type: String, required: true },
    targetValue: { type: Number, required: true, default: 0 },
    achievedValue: { type: Number, default: 0 },
    percentage: { type: Number, default: 0 },
    status: { type: String, enum: Object.values(TargetStatus), default: TargetStatus.ACTIVE },
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
  },
  { timestamps: true }
);

TargetSchema.index({ storeId: 1, month: 1 });
TargetSchema.index({ region: 1, month: 1 });

export const TargetModel = mongoose.model<ITarget>('Target', TargetSchema);
