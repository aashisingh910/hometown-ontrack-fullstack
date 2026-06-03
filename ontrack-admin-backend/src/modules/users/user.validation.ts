import { z } from 'zod';

const extraFields = {
  // Snake_case aliases accepted from seed data / bulk import
  full_name: z.string().min(1).optional(),
  employee_code: z.string().optional(),
  store_id: z.string().optional(),
  store_code: z.string().optional(),
  site_code: z.string().optional(),
  store_name: z.string().optional(),
  password_hash: z.string().optional(),
  // Camel-case store meta
  externalId: z.string().optional(),
  storeCode: z.string().optional(),
  siteCode: z.string().optional(),
  storeName: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  zone: z.string().optional(),
};

export const createUserSchema = z.object({
  // Accept both "fullName" and "full_name"
  fullName: z.string().min(1).optional(),
  email: z.string().email(),
  mobile: z.string().optional(),
  // Accept both "password" and "password_hash"
  password: z.string().min(6).optional(),
  role: z.enum(['ADMIN', 'MANAGER', 'STAFF']).optional(),
  designation: z.string().optional(),
  department: z.string().optional(),
  employeeCode: z.string().optional(),
  storeId: z.string().optional(),
  managerId: z.string().optional(),
  joiningDate: z.string().optional(),
  status: z.string().optional(),
  permissions: z.array(z.string()).optional(),
  ...extraFields,
}).refine((d) => d.fullName || d.full_name, {
  message: 'fullName (or full_name) is required',
  path: ['fullName'],
}).refine((d) => d.password || d.password_hash, {
  message: 'password (or password_hash) is required',
  path: ['password'],
});

export const updateUserSchema = z.object({
  fullName: z.string().min(1).optional(),
  email: z.string().email().optional(),
  mobile: z.string().optional(),
  role: z.enum(['ADMIN', 'MANAGER', 'STAFF']).optional(),
  designation: z.string().optional(),
  department: z.string().optional(),
  employeeCode: z.string().optional(),
  storeId: z.string().optional(),
  managerId: z.string().optional(),
  joiningDate: z.string().optional(),
  status: z.string().optional(),
  permissions: z.array(z.string()).optional(),
  ...extraFields,
});

export const assignStoreSchema = z.object({
  storeId: z.string().min(1),
});

export const assignManagerSchema = z.object({
  managerId: z.string().min(1),
});

// Normalise snake_case / seed-data field names to camelCase before saving
export const normaliseUserBody = (body: Record<string, unknown>): Record<string, unknown> => {
  const n: Record<string, unknown> = { ...body };

  if (!n.fullName && n.full_name) n.fullName = n.full_name;
  if (!n.employeeCode && n.employee_code) n.employeeCode = n.employee_code;
  if (!n.password && n.password_hash) n.password = n.password_hash;
  if (!n.storeId && n.store_id) n.storeId = n.store_id;
  if (!n.storeCode && n.store_code) n.storeCode = n.store_code;
  if (!n.siteCode && n.site_code) n.siteCode = n.site_code;
  if (!n.storeName && n.store_name) n.storeName = n.store_name;
  if (typeof n.status === 'string') n.status = (n.status as string).toUpperCase();

  // Remove snake_case duplicates so Mongoose doesn't store them as unknown fields
  delete n.full_name; delete n.employee_code; delete n.password_hash;
  delete n.store_id; delete n.store_code; delete n.site_code; delete n.store_name;

  return n;
};
