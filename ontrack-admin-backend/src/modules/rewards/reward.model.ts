import mongoose, { Document, Schema } from 'mongoose';

export interface IReward extends Document {
  title: string;
  description?: string;
  rewardType: string;
  points: number;
  badgeIcon?: string;
  assignedTo: mongoose.Types.ObjectId;
  issuedBy: mongoose.Types.ObjectId;
  issuedAt: Date;
  createdAt: Date;
  updatedAt: Date;
}

const RewardSchema = new Schema<IReward>(
  {
    title: { type: String, required: true, trim: true },
    description: String,
    rewardType: {
      type: String,
      required: true,
      enum: ['STAR_PERFORMER', 'BEST_ATTENDANCE', 'TOP_SALES', 'LEARNING_CHAMPION', 'CUSTOMER_DELIGHT', 'TEAM_PLAYER', 'SPECIAL'],
    },
    points: { type: Number, default: 0 },
    badgeIcon: String,
    assignedTo: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    issuedBy: { type: Schema.Types.ObjectId, ref: 'User', required: true },
    issuedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

export const RewardModel = mongoose.model<IReward>('Reward', RewardSchema);
