import mongoose, { Document, Schema } from 'mongoose';
import { Role } from '../../common/constants/roles';
import { UserStatus } from '../../common/constants/status';

export interface IUser extends Document {
  fullName: string;
  email: string;
  mobile?: string;
  password: string;
  role: Role;
  designation?: string;
  department?: string;
  employeeCode: string;
  storeId?: mongoose.Types.ObjectId;
  managerId?: mongoose.Types.ObjectId;
  joiningDate?: Date;
  status: UserStatus;
  profileImage?: string;
  permissions: string[];
  // Denormalised store meta (populated from seed / bulk import)
  externalId?: string;
  storeCode?: string;
  siteCode?: string;
  storeName?: string;
  city?: string;
  state?: string;
  zone?: string;
  createdAt: Date;
  updatedAt: Date;
}

const UserSchema = new Schema<IUser>(
  {
    fullName: { type: String, required: true, trim: true },
    email: { type: String, required: true, unique: true, lowercase: true, trim: true },
    mobile: { type: String, trim: true },
    password: { type: String, required: true },
    role: { type: String, enum: Object.values(Role), default: Role.STAFF },
    designation: { type: String, trim: true },
    department: { type: String, trim: true },
    employeeCode: { type: String, unique: true, trim: true },
    storeId: { type: Schema.Types.ObjectId, ref: 'Store' },
    managerId: { type: Schema.Types.ObjectId, ref: 'User' },
    joiningDate: { type: Date },
    status: { type: String, enum: Object.values(UserStatus), default: UserStatus.ACTIVE },
    profileImage: { type: String },
    permissions: [{ type: String }],
    externalId: { type: String, trim: true },
    storeCode: { type: String, trim: true },
    siteCode: { type: String, trim: true },
    storeName: { type: String, trim: true },
    city: { type: String, trim: true },
    state: { type: String, trim: true },
    zone: { type: String, trim: true },
  },
  { timestamps: true }
);

UserSchema.index({ email: 1 });
UserSchema.index({ role: 1, status: 1 });
UserSchema.index({ storeId: 1 });

export const UserModel = mongoose.model<IUser>('User', UserSchema);
