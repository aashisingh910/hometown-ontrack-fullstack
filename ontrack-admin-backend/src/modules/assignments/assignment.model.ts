import mongoose, { Document, Schema } from 'mongoose';
import { ContentStatus, DocumentStatus } from '../../common/constants/status';

export interface IAssignment extends Document {
  title: string;
  description: string;
  assignedToUserIds: mongoose.Types.ObjectId[];
  assignedStoreIds: mongoose.Types.ObjectId[];
  assignedRole?: string;
  dueDate?: Date;
  status: ContentStatus;
  createdBy: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

export interface IAssignmentSubmission extends Document {
  assignmentId: mongoose.Types.ObjectId;
  userId: mongoose.Types.ObjectId;
  textAnswer?: string;
  attachmentUrl?: string;
  submittedAt: Date;
  status: DocumentStatus;
  reviewedBy?: mongoose.Types.ObjectId;
  reviewRemarks?: string;
}

const AssignmentSchema = new Schema<IAssignment>(
  {
    title: { type: String, required: true, trim: true },
    description: { type: String, trim: true },
    assignedToUserIds: [{ type: Schema.Types.ObjectId, ref: 'User' }],
    assignedStoreIds: [{ type: Schema.Types.ObjectId, ref: 'Store' }],
    assignedRole: String,
    dueDate: Date,
    status: { type: String, enum: Object.values(ContentStatus), default: ContentStatus.DRAFT },
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
  },
  { timestamps: true }
);

const AssignmentSubmissionSchema = new Schema<IAssignmentSubmission>(
  {
    assignmentId: { type: Schema.Types.ObjectId, ref: 'Assignment', required: true },
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    textAnswer: String,
    attachmentUrl: String,
    submittedAt: { type: Date, default: Date.now },
    status: { type: String, enum: Object.values(DocumentStatus), default: DocumentStatus.PENDING },
    reviewedBy: { type: Schema.Types.ObjectId, ref: 'User' },
    reviewRemarks: String,
  },
  { timestamps: true }
);

export const AssignmentModel = mongoose.model<IAssignment>('Assignment', AssignmentSchema);
export const AssignmentSubmissionModel = mongoose.model<IAssignmentSubmission>('AssignmentSubmission', AssignmentSubmissionSchema);
