import mongoose, { Document, Schema } from 'mongoose';

export type CourseProgressStatus = 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED' | 'OVERDUE';

export interface ICourseProgress extends Document {
  userId: mongoose.Types.ObjectId;
  courseId: mongoose.Types.ObjectId;
  courseTitle: string;
  completionPercentage: number;
  status: CourseProgressStatus;
  startedAt?: Date;
  completedAt?: Date;
  lastAccessedAt?: Date;
  createdAt: Date;
  updatedAt: Date;
}

const CourseProgressSchema = new Schema<ICourseProgress>(
  {
    userId:               { type: Schema.Types.ObjectId, ref: 'User',   required: true },
    courseId:             { type: Schema.Types.ObjectId, ref: 'Course', required: true },
    courseTitle:          { type: String, trim: true },
    completionPercentage: { type: Number, default: 0, min: 0, max: 100 },
    status:               { type: String, enum: ['NOT_STARTED', 'IN_PROGRESS', 'COMPLETED', 'OVERDUE'], default: 'NOT_STARTED' },
    startedAt:            Date,
    completedAt:          Date,
    lastAccessedAt:       Date,
  },
  { timestamps: true }
);

CourseProgressSchema.index({ userId: 1 });
CourseProgressSchema.index({ courseId: 1 });
CourseProgressSchema.index({ userId: 1, courseId: 1 }, { unique: true });
CourseProgressSchema.index({ status: 1 });

export const CourseProgressModel = mongoose.model<ICourseProgress>(
  'CourseProgress',
  CourseProgressSchema
);
