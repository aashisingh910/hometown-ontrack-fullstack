import { Router } from 'express';
import { getCourses, getCourse, createCourse, updateCourse, deleteCourse, assignCourse, getCourseProgress } from './course.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createCourseSchema, updateCourseSchema } from './course.validation';

const router = Router();

// Extended analytics routes used by the frontend admin panel
router.get('/attempts', (_req, res) => res.json({ success: true, data: [] }));
router.get('/quiz-performance', (_req, res) => res.json({ success: true, data: [] }));
router.get('/certificates', (_req, res) => res.json({ success: true, data: [] }));

router.get('/', getCourses);
router.get('/:id', getCourse);
router.post('/', validate(createCourseSchema), createCourse);
router.put('/:id', validate(updateCourseSchema), updateCourse);
router.delete('/:id', deleteCourse);
router.post('/:id/assign', assignCourse);
router.get('/:id/progress', getCourseProgress);

export default router;
