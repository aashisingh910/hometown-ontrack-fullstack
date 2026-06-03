import { Router } from 'express';
import { getRegions, getRegion, createRegion, updateRegion, deleteRegion, getRegionPerformance } from './region.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createRegionSchema, updateRegionSchema } from './region.validation';

const router = Router();

router.get('/', getRegions);
router.get('/:id', getRegion);
router.post('/', validate(createRegionSchema), createRegion);
router.put('/:id', validate(updateRegionSchema), updateRegion);
router.delete('/:id', deleteRegion);
router.get('/:id/performance', getRegionPerformance);

export default router;
