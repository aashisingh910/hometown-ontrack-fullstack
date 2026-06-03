import mongoose, { Document, Schema } from 'mongoose';

export interface IStaffManagerStoreMapping extends Document {
  managerId: mongoose.Types.ObjectId;
  storeId: mongoose.Types.ObjectId;
  staffId: mongoose.Types.ObjectId;
  assignedFrom: Date;
  assignedTill?: Date;
  status: 'ACTIVE' | 'INACTIVE';
  createdBy?: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

const StaffManagerStoreMappingSchema = new Schema<IStaffManagerStoreMapping>(
  {
    managerId:   { type: Schema.Types.ObjectId, ref: 'User',  required: true },
    storeId:     { type: Schema.Types.ObjectId, ref: 'Store', required: true },
    staffId:     { type: Schema.Types.ObjectId, ref: 'User',  required: true },
    assignedFrom:{ type: Date, default: Date.now },
    assignedTill:{ type: Date },
    status:      { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
    createdBy:   { type: Schema.Types.ObjectId, ref: 'User' },
  },
  { timestamps: true }
);

StaffManagerStoreMappingSchema.index({ managerId: 1 });
StaffManagerStoreMappingSchema.index({ storeId: 1 });
StaffManagerStoreMappingSchema.index({ staffId: 1 });
StaffManagerStoreMappingSchema.index({ managerId: 1, storeId: 1 });
StaffManagerStoreMappingSchema.index({ managerId: 1, storeId: 1, staffId: 1 }, { unique: true });

export const StaffManagerStoreMappingModel = mongoose.model<IStaffManagerStoreMapping>(
  'StaffManagerStoreMapping',
  StaffManagerStoreMappingSchema
);
