import { Router } from 'express';
import { getStores, getStore, createStore, updateStore, deleteStore, getStoreHealth } from './store.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createStoreSchema, updateStoreSchema } from './store.validation';

const router = Router();

/**
 * @swagger
 * tags:
 *   name: Stores
 *   description: Store management
 */

router.get('/', getStores);
router.get('/:id', getStore);
router.post('/', validate(createStoreSchema), createStore);
router.put('/:id', validate(updateStoreSchema), updateStore);
router.delete('/:id', deleteStore);
router.get('/:id/health', getStoreHealth);

export default router;
