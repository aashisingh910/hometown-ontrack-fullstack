import mongoose, { Document, Schema } from 'mongoose';
import { DocumentStatus } from '../../common/constants/status';

export interface IDocument extends Document {
  userId: mongoose.Types.ObjectId;
  documentType: string;
  fileUrl: string;
  status: DocumentStatus;
  uploadedAt: Date;
  reviewedBy?: mongoose.Types.ObjectId;
  reviewRemarks?: string;
  createdAt: Date;
  updatedAt: Date;
}

const DocumentSchema = new Schema<IDocument>(
  {
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    documentType: {
      type: String,
      required: true,
      enum: ['AADHAR', 'PAN', 'PASSPORT', 'DRIVING_LICENSE', 'VOTER_ID', 'OFFER_LETTER', 'EXPERIENCE_LETTER', 'DEGREE', 'OTHER'],
    },
    fileUrl: { type: String, required: true },
    status: { type: String, enum: Object.values(DocumentStatus), default: DocumentStatus.PENDING },
    uploadedAt: { type: Date, default: Date.now },
    reviewedBy: { type: Schema.Types.ObjectId, ref: 'User' },
    reviewRemarks: String,
  },
  { timestamps: true }
);

export const DocumentModel = mongoose.model<IDocument>('Document', DocumentSchema);
