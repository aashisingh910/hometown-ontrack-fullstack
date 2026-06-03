import mongoose, { Document, Schema } from 'mongoose';

export type DocumentsStatus = 'COMPLETE' | 'PENDING' | 'MISSING';

export interface IEmployeeProfile extends Document {
  userId: mongoose.Types.ObjectId;
  gender?: 'MALE' | 'FEMALE' | 'OTHER';
  dateOfBirth?: Date;
  emergencyContactName?: string;
  emergencyContactMobile?: string;
  address?: string;
  city?: string;
  state?: string;
  experienceYears: number;
  languages: string[];
  skills: string[];
  profileCompletionPercentage: number;
  documentsStatus: DocumentsStatus;
  createdAt: Date;
  updatedAt: Date;
}

const EmployeeProfileSchema = new Schema<IEmployeeProfile>(
  {
    userId:                    { type: Schema.Types.ObjectId, ref: 'User', required: true, unique: true },
    gender:                    { type: String, enum: ['MALE', 'FEMALE', 'OTHER'] },
    dateOfBirth:               Date,
    emergencyContactName:      String,
    emergencyContactMobile:    String,
    address:                   String,
    city:                      String,
    state:                     String,
    experienceYears:           { type: Number, default: 0 },
    languages:                 [String],
    skills:                    [String],
    profileCompletionPercentage: { type: Number, default: 0 },
    documentsStatus:           { type: String, enum: ['COMPLETE', 'PENDING', 'MISSING'], default: 'PENDING' },
  },
  { timestamps: true }
);

EmployeeProfileSchema.index({ userId: 1 }, { unique: true });
EmployeeProfileSchema.index({ documentsStatus: 1 });

export const EmployeeProfileModel = mongoose.model<IEmployeeProfile>(
  'EmployeeProfile',
  EmployeeProfileSchema
);
