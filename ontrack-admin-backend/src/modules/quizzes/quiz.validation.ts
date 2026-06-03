import { z } from 'zod';

export const createQuizSchema = z.object({
  courseId: z.string().optional(),
  title: z.string().min(1),
  questions: z.array(z.object({
    questionText: z.string().min(1),
    questionType: z.enum(['MCQ', 'TRUE_FALSE']).optional(),
    options: z.array(z.string()).optional(),
    correctAnswer: z.string().optional(),
    marks: z.number().optional(),
  })).optional(),
  totalMarks: z.number().optional(),
  passingMarks: z.number().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']).optional(),
});

export const updateQuizSchema = createQuizSchema.partial();
