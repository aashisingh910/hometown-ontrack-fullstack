import mongoose, { Document, Schema } from 'mongoose';
import { ContentStatus } from '../../common/constants/status';

interface IContentSection {
  title: string;
  paragraph: string;
  order: number;
}

export interface ICourse extends Document {
  title: string;
  description: string;
  category: string;
  contentSections: IContentSection[];
  assignedRole?: string;
  assignedStoreIds: mongoose.Types.ObjectId[];
  assignedUserIds: mongoose.Types.ObjectId[];
  createdBy: mongoose.Types.ObjectId;
  dueDate?: Date;
  status: ContentStatus;
  createdAt: Date;
  updatedAt: Date;
}

const ContentSectionSchema = new Schema<IContentSection>({
  title: String,
  paragraph: String,
  order: { type: Number, default: 0 },
});

const CourseSchema = new Schema<ICourse>(
  {
    title: { type: String, required: true, trim: true },
    description: { type: String, trim: true },
    category: { type: String, trim: true },
    contentSections: [ContentSectionSchema],
    assignedRole: String,
    assignedStoreIds: [{ type: Schema.Types.ObjectId, ref: 'Store' }],
    assignedUserIds: [{ type: Schema.Types.ObjectId, ref: 'User' }],
    createdBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    dueDate: Date,
    status: { type: String, enum: Object.values(ContentStatus), default: ContentStatus.DRAFT },
  },
  { timestamps: true }
);

CourseSchema.index({ status: 1 });
CourseSchema.index({ category: 1 });

export const CourseModel = mongoose.model<ICourse>('Course', CourseSchema);
