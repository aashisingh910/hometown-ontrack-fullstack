import mongoose, { Document, Schema } from 'mongoose';

export type DailySalesStatus = 'WORKING' | 'WEEK_OFF' | 'LEAVE' | 'ABSENT' | 'HOLIDAY';

export interface IDailySales extends Document {
  employeeCode: string;
  userId?: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;
  managerId?: mongoose.Types.ObjectId;
  date: Date;
  department: string;
  status: DailySalesStatus;
  achievementValue?: number | null;
  rawValue?: string;
  createdAt: Date;
  updatedAt: Date;
}

const DailySalesSchema = new Schema<IDailySales>(
  {
    employeeCode:     { type: String, required: true, trim: true },
    userId:           { type: Schema.Types.ObjectId, ref: 'User' },
    storeId:          { type: Schema.Types.ObjectId, ref: 'Store' },
    managerId:        { type: Schema.Types.ObjectId, ref: 'User' },
    date:             { type: Date, required: true },
    department:       { type: String, required: true, trim: true },
    status:           { type: String, enum: ['WORKING', 'WEEK_OFF', 'LEAVE', 'ABSENT', 'HOLIDAY'], required: true },
    achievementValue: { type: Number, default: null },
    rawValue:         { type: String },
  },
  { timestamps: true }
);

// Unique per employee per day
DailySalesSchema.index({ employeeCode: 1, date: 1 }, { unique: true });
DailySalesSchema.index({ storeId: 1, date: 1 });
DailySalesSchema.index({ userId: 1, date: 1 });
DailySalesSchema.index({ department: 1, date: 1 });

export const DailySalesModel = mongoose.model<IDailySales>('DailySales', DailySalesSchema);
