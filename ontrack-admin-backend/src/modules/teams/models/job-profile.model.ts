import mongoose, { Document, Schema } from 'mongoose';

export interface IJobProfile extends Document {
  profileCode: string;
  profileName: string;
  department: string;
  role: string;
  functions: string;
  subFunction?: string;
  responsibilities?: string[];
  status: 'ACTIVE' | 'INACTIVE';
  createdAt: Date;
  updatedAt: Date;
}

const JobProfileSchema = new Schema<IJobProfile>(
  {
    profileCode:     { type: String, required: true, unique: true, trim: true },
    profileName:     { type: String, required: true, trim: true },
    department:      { type: String, required: true, trim: true },
    role:            { type: String, required: true, trim: true },
    functions:       { type: String, trim: true },
    subFunction:     { type: String, trim: true },
    responsibilities:[ { type: String } ],
    status:          { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
  },
  { timestamps: true }
);

JobProfileSchema.index({ department: 1, role: 1 });
JobProfileSchema.index({ status: 1 });

export const JobProfileModel = mongoose.model<IJobProfile>('JobProfile', JobProfileSchema);
