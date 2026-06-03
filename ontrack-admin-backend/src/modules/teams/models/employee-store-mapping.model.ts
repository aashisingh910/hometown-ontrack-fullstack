import mongoose, { Document, Schema } from 'mongoose';

export interface IEmployeeStoreMapping extends Document {
  employeeId: mongoose.Types.ObjectId;
  storeId: mongoose.Types.ObjectId;
  assignedFrom: Date;
  assignedTill?: Date;
  status: 'ACTIVE' | 'INACTIVE';
  createdBy?: mongoose.Types.ObjectId;
  createdAt: Date;
  updatedAt: Date;
}

const EmployeeStoreMappingSchema = new Schema<IEmployeeStoreMapping>(
  {
    employeeId:  { type: Schema.Types.ObjectId, ref: 'User',  required: true },
    storeId:     { type: Schema.Types.ObjectId, ref: 'Store', required: true },
    assignedFrom:{ type: Date, default: Date.now },
    assignedTill:{ type: Date },
    status:      { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
    createdBy:   { type: Schema.Types.ObjectId, ref: 'User' },
  },
  { timestamps: true }
);

EmployeeStoreMappingSchema.index({ employeeId: 1 });
EmployeeStoreMappingSchema.index({ storeId: 1 });
EmployeeStoreMappingSchema.index({ employeeId: 1, storeId: 1 });

export const EmployeeStoreMappingModel = mongoose.model<IEmployeeStoreMapping>(
  'EmployeeStoreMapping',
  EmployeeStoreMappingSchema
);
