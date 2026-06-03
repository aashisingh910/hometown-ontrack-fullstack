import { z } from 'zod';

const baseCourseSchema = z.object({
  // Accept both "title" and "name" (frontend form uses "name")
  title: z.string().min(1).optional(),
  name: z.string().min(1).optional(),
  description: z.string().optional(),
  // Accept both "category" and "department" (frontend form uses "department")
  category: z.string().optional(),
  department: z.string().optional(),
  contentSections: z.array(z.object({
    title: z.string(),
    paragraph: z.string(),
    order: z.number().optional(),
  })).optional(),
  assignedRole: z.string().optional(),
  assignedStoreIds: z.array(z.string()).optional(),
  assignedUserIds: z.array(z.string()).optional(),
  dueDate: z.string().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']).optional(),
  // Extra frontend-only fields — accepted but ignored by the model
  passMark: z.number().optional(),
  durationMin: z.number().optional(),
  questions: z.array(z.any()).optional(),
}).refine((d) => d.title || d.name, {
  message: 'title (or name) is required',
  path: ['title'],
});

// Normalise frontend field aliases before saving
export const normaliseCourseBody = (body: Record<string, unknown>) => ({
  ...body,
  title: (body.title as string) || (body.name as string),
  category: (body.category as string) || (body.department as string),
});

export const createCourseSchema = baseCourseSchema;

export const updateCourseSchema = z.object({
  title: z.string().min(1).optional(),
  name: z.string().min(1).optional(),
  description: z.string().optional(),
  category: z.string().optional(),
  department: z.string().optional(),
  contentSections: z.array(z.object({
    title: z.string(),
    paragraph: z.string(),
    order: z.number().optional(),
  })).optional(),
  assignedRole: z.string().optional(),
  assignedStoreIds: z.array(z.string()).optional(),
  assignedUserIds: z.array(z.string()).optional(),
  dueDate: z.string().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']).optional(),
  passMark: z.number().optional(),
  durationMin: z.number().optional(),
  questions: z.array(z.any()).optional(),
});
