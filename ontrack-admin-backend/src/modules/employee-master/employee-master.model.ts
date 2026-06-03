import mongoose, { Document, Schema } from 'mongoose';

export interface IEmployeeMaster extends Document {
  // Core identity
  employeeNumber: string;
  displayName: string;
  workEmail: string | null;
  workPhone: string;

  // Location
  location: string;
  employeeLocationSAP: string;
  city: string;
  state: string;
  employeeZone: string;

  // Job classification
  department: string;
  jobTitle: string;
  band: string;
  departmentCategory: string;
  format: string;
  subFormat: string;
  functions: string;
  subFunction: string;

  // Cost & profit accounting
  costCenterNo: string;
  costCenterDescription: string;
  profitCentre: string;
  siteCode: string;

  // App linkage (optional — set when employee is onboarded as an app user)
  userId?: mongoose.Types.ObjectId;
  storeId?: mongoose.Types.ObjectId;

  createdAt: Date;
  updatedAt: Date;
}

const EmployeeMasterSchema = new Schema<IEmployeeMaster>(
  {
    employeeNumber:       { type: String, required: true, unique: true, trim: true },
    displayName:          { type: String, required: true, trim: true },
    workEmail:            { type: String, default: null, trim: true },
    workPhone:            { type: String, trim: true },

    location:             { type: String, trim: true },
    employeeLocationSAP:  { type: String, trim: true },
    city:                 { type: String, trim: true },
    state:                { type: String, trim: true },
    employeeZone:         { type: String, trim: true },

    department:           { type: String, trim: true },
    jobTitle:             { type: String, trim: true },
    band:                 { type: String, trim: true },
    departmentCategory:   { type: String, trim: true },
    format:               { type: String, trim: true },
    subFormat:            { type: String, trim: true },
    functions:            { type: String, trim: true },
    subFunction:          { type: String, trim: true },

    costCenterNo:         { type: String, trim: true },
    costCenterDescription:{ type: String, trim: true },
    profitCentre:         { type: String, trim: true },
    siteCode:             { type: String, trim: true },

    userId:               { type: Schema.Types.ObjectId, ref: 'User' },
    storeId:              { type: Schema.Types.ObjectId, ref: 'Store' },
  },
  { timestamps: true }
);

EmployeeMasterSchema.index({ employeeNumber: 1 });
EmployeeMasterSchema.index({ siteCode: 1 });
EmployeeMasterSchema.index({ employeeZone: 1, state: 1 });
EmployeeMasterSchema.index({ department: 1 });
EmployeeMasterSchema.index({ band: 1 });

export const EmployeeMasterModel = mongoose.model<IEmployeeMaster>(
  'EmployeeMaster',
  EmployeeMasterSchema
);
