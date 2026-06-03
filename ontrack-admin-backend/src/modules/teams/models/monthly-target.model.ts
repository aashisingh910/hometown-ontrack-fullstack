import mongoose, { Document, Schema } from 'mongoose';

export interface IMonthlyTarget extends Document {
  employeeCode: string;
  userId?: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;
  managerId?: mongoose.Types.ObjectId;
  location?: string;
  department: string;
  month: string;           // "2026-05"
  targetValue?: number | null;
  achievedValue?: number | null;
  percentage?: number | null;
  status: 'ACTIVE' | 'CLOSED';
  sourceRowNumber?: number;
  createdAt: Date;
  updatedAt: Date;
}

const MonthlyTargetSchema = new Schema<IMonthlyTarget>(
  {
    employeeCode:  { type: String, required: true, trim: true },
    userId:        { type: Schema.Types.ObjectId, ref: 'User' },
    storeId:       { type: Schema.Types.ObjectId, ref: 'Store' },
    managerId:     { type: Schema.Types.ObjectId, ref: 'User' },
    location:      { type: String, trim: true },
    department:    { type: String, required: true, trim: true },
    month:         { type: String, required: true },
    targetValue:   { type: Number, default: null },
    achievedValue: { type: Number, default: null },
    percentage:    { type: Number, default: null },
    status:        { type: String, enum: ['ACTIVE', 'CLOSED'], default: 'ACTIVE' },
    sourceRowNumber: { type: Number },
  },
  { timestamps: true }
);

// Unique per employee + store + month + department (handles duplicate employee rows)
MonthlyTargetSchema.index({ employeeCode: 1, storeId: 1, month: 1, department: 1 });
MonthlyTargetSchema.index({ storeId: 1, month: 1 });
MonthlyTargetSchema.index({ userId: 1, month: 1 });
MonthlyTargetSchema.index({ department: 1, month: 1 });

export const MonthlyTargetModel = mongoose.model<IMonthlyTarget>('MonthlyTarget', MonthlyTargetSchema);
