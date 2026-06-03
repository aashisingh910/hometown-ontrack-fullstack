import { z } from 'zod';

export const createStaffSchema = z.object({
  fullName:    z.string().min(2, 'Name required'),
  email:       z.string().email().optional().or(z.literal('')),
  mobile:      z.string().optional(),
  designation: z.string().min(1, 'Designation required'),
  department:  z.string().min(1, 'Department required'),
  employeeCode:z.string().min(1, 'Employee code required'),
  storeId:     z.string().min(24).optional(),
  managerId:   z.string().min(24).optional(),
  band:        z.string().optional(),
  zone:        z.string().optional(),
  status:      z.enum(['ACTIVE','INACTIVE']).optional(),
  password:    z.string().min(6).optional(),
});

export const updateStaffSchema = z.object({
  fullName:    z.string().min(2).optional(),
  email:       z.string().email().optional().or(z.literal('')),
  mobile:      z.string().optional(),
  designation: z.string().optional(),
  department:  z.string().optional(),
  band:        z.string().optional(),
  zone:        z.string().optional(),
  status:      z.enum(['ACTIVE','INACTIVE','BLOCKED']).optional(),
});

export const mapStaffSchema = z.object({
  body: z.object({
    managerId: z.string().min(24, 'Invalid managerId'),
    storeId:   z.string().min(24, 'Invalid storeId'),
    staffId:   z.string().min(24, 'Invalid staffId'),
  }),
});

export const bulkMapSchema = z.object({
  body: z.object({
    entries: z.array(
      z.object({
        managerId: z.string().min(24),
        storeId:   z.string().min(24),
        staffId:   z.string().min(24),
      })
    ).min(1, 'At least one entry required').max(100, 'Max 100 entries per request'),
  }),
});

export const changeStoreSchema = z.object({
  body: z.object({
    newStoreId: z.string().min(24, 'Invalid newStoreId'),
    managerId:  z.string().min(24, 'Invalid managerId'),
  }),
});

export const changeManagerSchema = z.object({
  body: z.object({
    newManagerId: z.string().min(24, 'Invalid newManagerId'),
  }),
});
