import mongoose, { Document, Schema } from 'mongoose';

export interface ICertificate extends Document {
  userId: mongoose.Types.ObjectId;
  courseId?: mongoose.Types.ObjectId;
  certificateTitle: string;
  certificateUrl?: string;
  issueDate: Date;
  qrCode?: string;
  createdAt: Date;
  updatedAt: Date;
}

const CertificateSchema = new Schema<ICertificate>(
  {
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    courseId: { type: Schema.Types.ObjectId, ref: 'Course' },
    certificateTitle: { type: String, required: true, trim: true },
    certificateUrl: String,
    issueDate: { type: Date, default: Date.now },
    qrCode: String,
  },
  { timestamps: true }
);

export const CertificateModel = mongoose.model<ICertificate>('Certificate', CertificateSchema);
