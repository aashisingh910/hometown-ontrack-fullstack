import { Router } from 'express';
import { getQuizzes, getQuiz, createQuiz, updateQuiz, deleteQuiz, getAllResults, getQuizResults } from './quiz.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createQuizSchema, updateQuizSchema } from './quiz.validation';

const router = Router();
router.get('/', getQuizzes);
router.get('/results', getAllResults);
router.get('/:id', getQuiz);
router.post('/', validate(createQuizSchema), createQuiz);
router.put('/:id', validate(updateQuizSchema), updateQuiz);
router.delete('/:id', deleteQuiz);
router.get('/:id/results', getQuizResults);
export default router;
