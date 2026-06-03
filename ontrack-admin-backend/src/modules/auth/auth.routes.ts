import { Router } from 'express';
import { login, getMe, logout, changePassword } from './auth.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { authMiddleware } from '../../common/middleware/auth.middleware';
import { adminMiddleware } from '../../common/middleware/admin.middleware';
import { authRateLimiter } from '../../common/middleware/rate-limit.middleware';
import { loginSchema, changePasswordSchema } from './auth.validation';

const router = Router();

/**
 * @swagger
 * /api/v1/auth/admin/login:
 *   post:
 *     tags: [Auth]
 *     summary: Admin login
 *     security: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             properties:
 *               email:
 *                 type: string
 *               password:
 *                 type: string
 *     responses:
 *       200:
 *         description: Login successful
 */
router.post('/admin/login', authRateLimiter, validate(loginSchema), login);
router.get('/me', authMiddleware, adminMiddleware, getMe);
router.post('/logout', authMiddleware, adminMiddleware, logout);
router.post('/change-password', authMiddleware, adminMiddleware, validate(changePasswordSchema), changePassword);

export default router;
