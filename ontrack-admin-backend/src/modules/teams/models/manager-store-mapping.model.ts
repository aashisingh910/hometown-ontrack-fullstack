import mongoose, { Document, Schema } from 'mongoose';

export interface IManagerStoreMapping extends Document {
  managerId: mongoose.Types.ObjectId;
  storeId: mongoose.Types.ObjectId;
  assignedFrom: Date;
  assignedTill?: Date;
  status: 'ACTIVE' | 'INACTIVE';
  createdBy?: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

const ManagerStoreMappingSchema = new Schema<IManagerStoreMapping>(
  {
    managerId:   { type: Schema.Types.ObjectId, ref: 'User',  required: true },
    storeId:     { type: Schema.Types.ObjectId, ref: 'Store', required: true },
    assignedFrom:{ type: Date, default: Date.now },
    assignedTill:{ type: Date },
    status:      { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
    createdBy:   { type: Schema.Types.ObjectId, ref: 'User' },
  },
  { timestamps: true }
);

ManagerStoreMappingSchema.index({ managerId: 1 });
ManagerStoreMappingSchema.index({ storeId: 1 });
ManagerStoreMappingSchema.index({ managerId: 1, storeId: 1 });

export const ManagerStoreMappingModel = mongoose.model<IManagerStoreMapping>(
  'ManagerStoreMapping',
  ManagerStoreMappingSchema
);
