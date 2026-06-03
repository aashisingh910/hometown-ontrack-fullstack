import mongoose, { Document, Schema } from 'mongoose';

export interface IRegion extends Document {
  regionName: string;
  zone: string;
  stateList: string[];
  regionalManagerName?: string;
  regionalManagerEmail?: string;
  status: 'ACTIVE' | 'INACTIVE';
  createdAt: Date;
  updatedAt: Date;
}

const RegionSchema = new Schema<IRegion>(
  {
    regionName: { type: String, required: true, unique: true, trim: true },
    zone: { type: String, required: true, trim: true },
    stateList: [{ type: String, trim: true }],
    regionalManagerName: { type: String, trim: true },
    regionalManagerEmail: { type: String, trim: true, lowercase: true },
    status: { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
  },
  { timestamps: true }
);

export const RegionModel = mongoose.model<IRegion>('Region', RegionSchema);
