import mongoose, { Document, Schema } from 'mongoose';
import { TicketStatus, Priority } from '../../common/constants/status';

interface IComment {
  userId: mongoose.Types.ObjectId;
  message: string;
  createdAt: Date;
}

export interface ITicket extends Document {
  title: string;
  description: string;
  ticketType: string;
  priority: Priority;
  status: TicketStatus;
  raisedBy: mongoose.Types.ObjectId;
  assignedTo?: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;
  comments: IComment[];
  attachments: string[];
  createdAt: Date;
  updatedAt: Date;
}

const CommentSchema = new Schema<IComment>({
  userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
  message: { type: String, required: true },
  createdAt: { type: Date, default: Date.now },
});

const TicketSchema = new Schema<ITicket>(
  {
    title: { type: String, required: true, trim: true },
    description: { type: String, required: true },
    ticketType: {
      type: String,
      required: true,
      enum: ['ATTENDANCE_ISSUE', 'TRAINING_ISSUE', 'TARGET_ISSUE', 'CUSTOMER_COMPLAINT', 'STORE_MAINTENANCE', 'IT_SUPPORT', 'POS_ISSUE', 'PRODUCT_AVAILABILITY'],
    },
    priority: { type: String, enum: Object.values(Priority), default: Priority.MEDIUM },
    status: { type: String, enum: Object.values(TicketStatus), default: TicketStatus.OPEN },
    raisedBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    assignedTo: { type: Schema.Types.ObjectId, ref: 'User' },
    storeId: { type: Schema.Types.ObjectId, ref: 'Store' },
    comments: [CommentSchema],
    attachments: [String],
  },
  { timestamps: true }
);

TicketSchema.index({ status: 1, priority: 1 });
TicketSchema.index({ storeId: 1, status: 1 });

export const TicketModel = mongoose.model<ITicket>('Ticket', TicketSchema);
