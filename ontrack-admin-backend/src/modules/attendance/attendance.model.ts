import mongoose, { Document, Schema } from 'mongoose';
import { AttendanceStatus, CorrectionStatus } from '../../common/constants/status';

interface ISession {
  checkInTime?: Date;
  checkOutTime?: Date;
  checkInLatitude?: number;
  checkInLongitude?: number;
  checkOutLatitude?: number;
  checkOutLongitude?: number;
  lateReason?: string;
  earlyCheckoutReason?: string;
}

export interface IAttendance extends Document {
  userId: mongoose.Types.ObjectId;
  storeId: mongoose.Types.ObjectId;
  date: Date;
  sessions: ISession[];
  status: AttendanceStatus;
  totalWorkingMinutes: number;
  correctionStatus: CorrectionStatus;
  correctionReason?: string;
  approvedBy?: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

const SessionSchema = new Schema<ISession>({
  checkInTime: Date,
  checkOutTime: Date,
  checkInLatitude: Number,
  checkInLongitude: Number,
  checkOutLatitude: Number,
  checkOutLongitude: Number,
  lateReason: String,
  earlyCheckoutReason: String,
});

const AttendanceSchema = new Schema<IAttendance>(
  {
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    storeId: { type: Schema.Types.ObjectId, ref: 'Store', required: true },
    date: { type: Date, required: true },
    sessions: [SessionSchema],
    status: { type: String, enum: Object.values(AttendanceStatus), default: AttendanceStatus.ABSENT },
    totalWorkingMinutes: { type: Number, default: 0 },
    correctionStatus: { type: String, enum: Object.values(CorrectionStatus), default: CorrectionStatus.NONE },
    correctionReason: String,
    approvedBy: { type: Schema.Types.ObjectId, ref: 'User' },
  },
  { timestamps: true }
);

AttendanceSchema.index({ userId: 1, date: 1 });
AttendanceSchema.index({ storeId: 1, date: 1 });
AttendanceSchema.index({ date: 1, status: 1 });

export const AttendanceModel = mongoose.model<IAttendance>('Attendance', AttendanceSchema);
