import mongoose, { Document, Schema } from 'mongoose';
import { ContentStatus } from '../../common/constants/status';

interface IChecklistItem {
  _id?: mongoose.Types.ObjectId;
  title: string;
  description?: string;
  required: boolean;
}

interface IChecklistResponse {
  itemId: mongoose.Types.ObjectId;
  answer: 'YES' | 'NO';
  remarks?: string;
  attachmentUrl?: string;
}

export interface IChecklist extends Document {
  title: string;
  checklistType: string;
  description?: string;
  items: IChecklistItem[];
  assignedStoreIds: mongoose.Types.ObjectId[];
  assignedRole?: string;
  assignedUserIds: mongoose.Types.ObjectId[];
  createdBy: mongoose.Types.ObjectId;
  dueDate?: Date;
  status: ContentStatus;
  createdAt: Date;
  updatedAt: Date;
}

export interface IChecklistSubmission extends Document {
  checklistId: mongoose.Types.ObjectId;
  userId: mongoose.Types.ObjectId;
  storeId: mongoose.Types.ObjectId;
  responses: IChecklistResponse[];
  submittedAt: Date;
  status: string;
}

const ChecklistItemSchema = new Schema<IChecklistItem>({
  title: { type: String, required: true },
  description: String,
  required: { type: Boolean, default: false },
});

const ChecklistSchema = new Schema<IChecklist>(
  {
    title: { type: String, required: true, trim: true },
    checklistType: {
      type: String,
      required: true,
      enum: ['STORE_OPENING', 'STORE_CLOSING', 'DISPLAY_CLEANLINESS', 'CUSTOMER_FOLLOWUP', 'LIGHTING_DECOR', 'FESTIVE_SETUP', 'SAFETY'],
    },
    description: String,
    items: [ChecklistItemSchema],
    assignedStoreIds: [{ type: Schema.Types.ObjectId, ref: 'Store' }],
    assignedRole: String,
    assignedUserIds: [{ type: Schema.Types.ObjectId, ref: 'User' }],
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    dueDate: Date,
    status: { type: String, enum: Object.values(ContentStatus), default: ContentStatus.DRAFT },
  },
  { timestamps: true }
);

const ChecklistResponseSchema = new Schema<IChecklistResponse>({
  itemId: { type: Schema.Types.ObjectId },
  answer: { type: String, enum: ['YES', 'NO'] },
  remarks: String,
  attachmentUrl: String,
});

const ChecklistSubmissionSchema = new Schema<IChecklistSubmission>(
  {
    checklistId: { type: Schema.Types.ObjectId, ref: 'Checklist', required: true },
    userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    storeId: { type: Schema.Types.ObjectId, ref: 'Store', required: true },
    responses: [ChecklistResponseSchema],
    submittedAt: { type: Date, default: Date.now },
    status: { type: String, default: 'SUBMITTED' },
  },
  { timestamps: true }
);

export const ChecklistModel = mongoose.model<IChecklist>('Checklist', ChecklistSchema);
export const ChecklistSubmissionModel = mongoose.model<IChecklistSubmission>('ChecklistSubmission', ChecklistSubmissionSchema);
