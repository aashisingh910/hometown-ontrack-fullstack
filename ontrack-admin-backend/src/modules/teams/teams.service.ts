import { Request } from 'express';
import { teamsRepository } from './teams.repository';
import { getPaginationOptions, buildPaginatedResult } from '../../common/utils/pagination';
import { UserModel } from '../users/user.model';
import { StoreModel } from '../stores/store.model';

export class TeamsService {

  // ── Admin: full team list ───────────────────────────────────────────────────

  async getAdminTeams(req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const { storeId, managerId, region, status, search, department, unmappedOnly } = req.query;

    const userFilter: Record<string, unknown> = { role: 'STAFF' };
    if (status)     userFilter.status     = status;
    if (storeId)    userFilter.storeId    = storeId;
    if (department) userFilter.department = department;
    if (unmappedOnly === 'true') {
      userFilter.$or = [
        { storeId: null }, { storeId: { $exists: false } },
        { managerId: null }, { managerId: { $exists: false } },
      ];
    }
    if (search) {
      userFilter.$or = [
        { fullName:     { $regex: search, $options: 'i' } },
        { employeeCode: { $regex: search, $options: 'i' } },
        { email:        { $regex: search, $options: 'i' } },
        { mobile:       { $regex: search, $options: 'i' } },
      ];
    }

    // Region filter requires joining through store
    if (region) {
      const storesByRegion = await StoreModel.find({ region: String(region) } as any).select('_id').lean();
      const regionStoreIds = storesByRegion.map((s) => String(s._id));
      userFilter.storeId = { $in: regionStoreIds };
    }

    let staffIds: string[];
    if (managerId) {
      staffIds = await teamsRepository.getStaffIds(String(managerId), storeId as string | undefined);
    } else {
      staffIds = await teamsRepository.getAllStaffIds(userFilter);
    }

    const [summary, staff] = await Promise.all([
      teamsRepository.getTeamSummary(staffIds),
      teamsRepository.getTeamMembers(staffIds, skip, limit),
    ]);

    // Attach mappingStatus to each staff member
    const pageStaffIds = staff.map((s: any) => s.id);
    const mappingMap = await teamsRepository.getMappingStatusMap(pageStaffIds);
    const staffWithMapping = staff.map((s: any) => {
      const base = mappingMap.get(s.id) as any || {};
      return {
        ...s,
        mappingStatus: {
          hasStore:  !!s.store,
          hasManager: !!s.manager,
          hasEmployeeStoreMapping: base.hasEmployeeStoreMapping ?? false,
          hasStaffManagerStoreMapping: base.hasStaffManagerStoreMapping ?? false,
        },
      };
    });

    return {
      summary,
      ...buildPaginatedResult(staffWithMapping, staffIds.length, { page, limit, skip }),
    };
  }

  // ── Admin: create staff ─────────────────────────────────────────────────────
  async createStaff(body: Record<string, unknown>, createdBy?: string) {
    return teamsRepository.createStaff(body, createdBy);
  }

  // ── Admin: update staff ─────────────────────────────────────────────────────
  async updateStaff(staffId: string, body: Record<string, unknown>) {
    return teamsRepository.updateStaff(staffId, body);
  }

  // ── Admin: delete (deactivate) staff ────────────────────────────────────────
  async deleteStaff(staffId: string, hard = false) {
    return teamsRepository.deleteStaff(staffId, hard);
  }

  // ── Admin: national summary ─────────────────────────────────────────────────
  async getSummary() {
    return teamsRepository.getNationalSummary();
  }

  // ── Admin: unmapped staff ───────────────────────────────────────────────────
  async getUnmappedStaff() {
    return teamsRepository.getUnmappedStaff();
  }

  // ── Admin: store-manager mapping view ──────────────────────────────────────
  async getStoreManagerMapping() {
    return teamsRepository.getStoreManagerMapping();
  }

  // ── Admin: assign manager to store ─────────────────────────────────────────
  async assignManagerToStore(managerId: string, storeId: string, createdBy?: string) {
    return teamsRepository.assignManagerToStore(managerId, storeId, createdBy);
  }

  // ── Admin: filter options ──────────────────────────────────────────────────
  async getFilterOptions() {
    return teamsRepository.getFilterOptions();
  }

  // ── Admin: team by store ────────────────────────────────────────────────────

  async getTeamByStore(storeId: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const store = await StoreModel.findById(storeId).lean();
    if (!store) throw new Error('Store not found');

    const staffIds = await teamsRepository.getStaffIdsByStore(storeId);
    const [summary, staff] = await Promise.all([
      teamsRepository.getTeamSummary(staffIds),
      teamsRepository.getTeamMembers(staffIds, skip, limit),
    ]);

    return {
      store,
      summary,
      ...buildPaginatedResult(staff, staffIds.length, { page, limit, skip }),
    };
  }

  // ── Admin: team by manager ──────────────────────────────────────────────────

  async getTeamByManager(managerId: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const manager = await UserModel.findById(managerId).select('-password').lean();
    if (!manager) throw new Error('Manager not found');

    const managerStore = await teamsRepository.getManagerStore(managerId);
    const staffIds = await teamsRepository.getStaffIds(managerId);
    const [summary, staff] = await Promise.all([
      teamsRepository.getTeamSummary(staffIds),
      teamsRepository.getTeamMembers(staffIds, skip, limit),
    ]);

    return {
      manager,
      store: managerStore,
      summary,
      ...buildPaginatedResult(staff, staffIds.length, { page, limit, skip }),
    };
  }

  // ── Admin / Manager: individual staff profile ───────────────────────────────

  async getStaffProfile(staffId: string) {
    return teamsRepository.getStaffProfile(staffId);
  }

  // ── Admin: map staff ────────────────────────────────────────────────────────

  async mapStaff(managerId: string, storeId: string, staffId: string, createdBy?: string) {
    return teamsRepository.createStaffMapping(managerId, storeId, staffId, createdBy);
  }

  async bulkMapStaff(
    entries: Array<{ managerId: string; storeId: string; staffId: string }>,
    createdBy?: string
  ) {
    return teamsRepository.bulkCreateMappings(entries, createdBy);
  }

  async changeStore(staffId: string, newStoreId: string, managerId: string, createdBy?: string) {
    return teamsRepository.changeStaffStore(staffId, newStoreId, managerId, createdBy);
  }

  async changeManager(staffId: string, newManagerId: string, createdBy?: string) {
    return teamsRepository.changeStaffManager(staffId, newManagerId, createdBy);
  }

  // ── Manager: own team ───────────────────────────────────────────────────────

  async getManagerTeam(managerId: string, req: Request) {
    const { page, limit, skip } = getPaginationOptions(req);
    const store = await teamsRepository.getManagerStore(managerId);
    const staffIds = await teamsRepository.getStaffIds(managerId);

    const [summary, staff] = await Promise.all([
      teamsRepository.getTeamSummary(staffIds),
      teamsRepository.getTeamMembers(staffIds, skip, limit),
    ]);

    return {
      store,
      summary,
      ...buildPaginatedResult(staff, staffIds.length, { page, limit, skip }),
    };
  }
}

export const teamsService = new TeamsService();
