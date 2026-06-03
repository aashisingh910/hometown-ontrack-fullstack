import mongoose, { Document, Schema } from 'mongoose';

export type SkillLevel = 'BEGINNER' | 'INTERMEDIATE' | 'ADVANCED' | 'EXPERT';
export type SkillMatrixStatus = 'NEEDS_TRAINING' | 'IMPROVING' | 'READY' | 'HIGH_PERFORMER';

interface ISkillEntry {
  skillName: string;
  category: string;
  currentLevel: SkillLevel;
  targetLevel: SkillLevel;
  score: number;
  lastAssessedAt?: Date;
  assessedBy?: mongoose.Types.ObjectId;
}

export interface ISkillMatrix extends Document {
  userId: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;
  managerId?: mongoose.Types.ObjectId;
  skills: ISkillEntry[];
  overallScore: number;
  status: SkillMatrixStatus;
  createdAt: Date;
  updatedAt: Date;
}

const LEVELS: SkillLevel[] = ['BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT'];

const SkillEntrySchema = new Schema<ISkillEntry>(
  {
    skillName:      { type: String, required: true, trim: true },
    category:       { type: String, trim: true },
    currentLevel:   { type: String, enum: LEVELS, default: 'BEGINNER' },
    targetLevel:    { type: String, enum: LEVELS, default: 'INTERMEDIATE' },
    score:          { type: Number, default: 0, min: 0, max: 100 },
    lastAssessedAt: Date,
    assessedBy:     { type: Schema.Types.ObjectId, ref: 'User' },
  },
  { _id: false }
);

const SkillMatrixSchema = new Schema<ISkillMatrix>(
  {
    userId:       { type: Schema.Types.ObjectId, ref: 'User',  required: true, unique: true },
    storeId:      { type: Schema.Types.ObjectId, ref: 'Store' },
    managerId:    { type: Schema.Types.ObjectId, ref: 'User' },
    skills:       [SkillEntrySchema],
    overallScore: { type: Number, default: 0, min: 0, max: 100 },
    status: {
      type: String,
      enum: ['NEEDS_TRAINING', 'IMPROVING', 'READY', 'HIGH_PERFORMER'],
      default: 'NEEDS_TRAINING',
    },
  },
  { timestamps: true }
);

SkillMatrixSchema.index({ userId: 1 }, { unique: true });
SkillMatrixSchema.index({ storeId: 1 });
SkillMatrixSchema.index({ managerId: 1 });
SkillMatrixSchema.index({ overallScore: -1 });
SkillMatrixSchema.index({ status: 1 });

export const SkillMatrixModel = mongoose.model<ISkillMatrix>(
  'SkillMatrix',
  SkillMatrixSchema
);
