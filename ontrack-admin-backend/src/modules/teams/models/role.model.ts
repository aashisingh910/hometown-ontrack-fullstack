import mongoose, { Document, Schema } from 'mongoose';

export interface IRole extends Document {
  roleName: 'ADMIN' | 'MANAGER' | 'STAFF';
  description?: string;
  permissions: string[];
  status: 'ACTIVE' | 'INACTIVE';
  createdAt: Date;
  updatedAt: Date;
}

const RoleSchema = new Schema<IRole>(
  {
    roleName:    { type: String, required: true, unique: true, enum: ['ADMIN', 'MANAGER', 'STAFF'] },
    description: String,
    permissions: [String],
    status:      { type: String, enum: ['ACTIVE', 'INACTIVE'], default: 'ACTIVE' },
  },
  { timestamps: true }
);

RoleSchema.index({ roleName: 1 }, { unique: true });
RoleSchema.index({ status: 1 });

export const RoleModel = mongoose.model<IRole>('Role', RoleSchema);
