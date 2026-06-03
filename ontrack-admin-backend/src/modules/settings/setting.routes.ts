import { Router } from 'express';
import { getSettings, updateSettings } from './setting.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { updateSettingSchema } from './setting.validation';

const router = Router();
router.get('/', getSettings);
router.put('/', validate(updateSettingSchema), updateSettings);
export default router;
