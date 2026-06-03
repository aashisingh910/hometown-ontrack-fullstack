import mongoose, { Document, Schema } from 'mongoose';
import { StoreStatus } from '../../common/constants/status';

export interface IStore extends Document {
  storeCode: string;
  storeName: string;
  city: string;
  state: string;
  region: string;
  zone: string;
  address: string;
  latitude?: number;
  longitude?: number;
  geofenceRadiusMeters: number;
  managerId?: mongoose.Types.ObjectId;
  openingTime: string;
  closingTime: string;
  status: StoreStatus;
  createdAt: Date;
  updatedAt: Date;
}

const StoreSchema = new Schema<IStore>(
  {
    storeCode: { type: String, required: true, unique: true, trim: true },
    storeName: { type: String, required: true, trim: true },
    city: { type: String, required: true, trim: true },
    state: { type: String, required: true, trim: true },
    region: { type: String, required: true, trim: true },
    zone: { type: String, required: true, trim: true },
    address: { type: String, required: true, trim: true },
    latitude: { type: Number },
    longitude: { type: Number },
    geofenceRadiusMeters: { type: Number, default: 200 },
    managerId: { type: Schema.Types.ObjectId, ref: 'User' },
    openingTime: { type: String, default: '09:00' },
    closingTime: { type: String, default: '21:00' },
    status: { type: String, enum: Object.values(StoreStatus), default: StoreStatus.ACTIVE },
  },
  { timestamps: true }
);

StoreSchema.index({ region: 1, status: 1 });
StoreSchema.index({ storeCode: 1 });

export const StoreModel = mongoose.model<IStore>('Store', StoreSchema);
