import { Router } from 'express';
import {
  getUsers, getUser, createUser, updateUser, deleteUser,
  getManagers, createManager,
  getStaff, createStaffMember,
  assignStore, assignManager, bulkImport,
  getEnrichedEmployees,
} from './user.controller';
import { validate } from '../../common/middleware/validate.middleware';
import { createUserSchema, updateUserSchema, assignStoreSchema, assignManagerSchema } from './user.validation';

const router = Router();

// General users
router.get('/', getUsers);
router.get('/:id', getUser);

// router.post('/', validate(createUserSchema), createUser);
router.post('/', createUser);
router.put('/:id', validate(updateUserSchema), updateUser);
router.delete('/:id', deleteUser);
router.put('/:id/assign-store', validate(assignStoreSchema), assignStore);
router.put('/:id/assign-manager', validate(assignManagerSchema), assignManager);
router.post('/bulk-import', bulkImport);

export default router;

// Separate manager/staff routers
export const managerRouter = Router();
managerRouter.get('/', getManagers);
managerRouter.get('/:id', getUser);
managerRouter.post('/', validate(createUserSchema), createManager);
managerRouter.put('/:id', validate(updateUserSchema), updateUser);
managerRouter.delete('/:id', deleteUser);

export const staffRouter = Router();
staffRouter.get('/', getStaff);
staffRouter.post('/', validate(createUserSchema), createStaffMember);
staffRouter.put('/:id', validate(updateUserSchema), updateUser);
staffRouter.delete('/:id', deleteUser);

// /admin/employees — alias that the frontend admin panel uses
export const employeeRouter = Router();
employeeRouter.get('/enriched', getEnrichedEmployees);
employeeRouter.get('/', getStaff);
employeeRouter.get('/:id', getUser);
employeeRouter.post('/', validate(createUserSchema), createStaffMember);
employeeRouter.put('/:id', validate(updateUserSchema), updateUser);
employeeRouter.delete('/:id', deleteUser);
