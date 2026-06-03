import { Router } from 'express';
import { validate } from '../../common/middleware/validate.middleware';
import {
  adminGetTeams,
  adminGetTeamByStore,
  adminGetTeamByManager,
  adminGetStaffProfile,
  adminMapStaff,
  adminBulkMap,
  adminChangeStore,
  adminChangeManager,
  adminGetSummary,
  adminGetUnmapped,
  adminGetStoreManagerMapping,
  adminAssignManagerToStore,
  adminGetFilters,
  adminCreateStaff,
  adminUpdateStaff,
  adminDeleteStaff,
  managerGetTeam,
  managerGetStaffProfile,
} from './teams.controller';
import {
  mapStaffSchema,
  bulkMapSchema,
  changeStoreSchema,
  changeManagerSchema,
  createStaffSchema,
  updateStaffSchema,
} from './teams.validation';

// ── Admin Teams Router (/api/v1/admin/teams) ─────────────────────────────────
export const adminTeamsRouter = Router();

// Static routes first (must precede /:staffId)
adminTeamsRouter.get('/summary',               adminGetSummary);
adminTeamsRouter.get('/unmapped',              adminGetUnmapped);
adminTeamsRouter.get('/store-manager-mapping', adminGetStoreManagerMapping);
adminTeamsRouter.get('/filters',               adminGetFilters);
adminTeamsRouter.get('/by-store/:storeId',     adminGetTeamByStore);
adminTeamsRouter.get('/by-manager/:managerId', adminGetTeamByManager);
adminTeamsRouter.get('/',                      adminGetTeams);
adminTeamsRouter.post('/',                     validate(createStaffSchema), adminCreateStaff);
adminTeamsRouter.get('/:staffId',              adminGetStaffProfile);
adminTeamsRouter.put('/:staffId',              validate(updateStaffSchema), adminUpdateStaff);
adminTeamsRouter.delete('/:staffId',           adminDeleteStaff);

adminTeamsRouter.post('/map-staff',             validate(mapStaffSchema), adminMapStaff);
adminTeamsRouter.post('/bulk-map',              validate(bulkMapSchema),  adminBulkMap);
adminTeamsRouter.post('/assign-manager-to-store', adminAssignManagerToStore);

adminTeamsRouter.put('/:staffId/change-store',   validate(changeStoreSchema),   adminChangeStore);
adminTeamsRouter.put('/:staffId/change-manager', validate(changeManagerSchema), adminChangeManager);

// ── Manager Teams Router (/api/v1/manager/team) ──────────────────────────────
export const managerTeamRouter = Router();

managerTeamRouter.get('/',          managerGetTeam);
managerTeamRouter.get('/:staffId',  managerGetStaffProfile);

export default adminTeamsRouter;
