import { Request, Response } from 'express';
import { userService } from './user.service';
import { successResponse } from '../../common/utils/api-response';
import { asyncHandler } from '../../common/utils/async-handler';
import { createAuditLog } from '../../common/middleware/audit.middleware';
import { Role } from '../../common/constants/roles';

export const getUsers = asyncHandler(async (req: Request, res: Response) => {
  const result = await userService.getAll(req);
  return successResponse(res, 'Users fetched successfully', result);
});

export const getManagers = asyncHandler(async (req: Request, res: Response) => {
  const result = await userService.getAll(req, Role.MANAGER);
  return successResponse(res, 'Managers fetched successfully', result);
});

export const getStaff = asyncHandler(async (req: Request, res: Response) => {
  const result = await userService.getAll(req, Role.STAFF);
  return successResponse(res, 'Staff fetched successfully', result);
});

export const getUser = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.getById(String(req.params.id));
  return successResponse(res, 'User fetched successfully', user);
});

export const createUser = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.create(req.body);
  await createAuditLog(req, 'CREATE_USER', 'USERS', user._id.toString(), null, { email: req.body.email, role: req.body.role });
  return successResponse(res, 'User created successfully', user, 201);
});

export const createManager = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.create(req.body, Role.MANAGER);
  await createAuditLog(req, 'CREATE_MANAGER', 'USERS', user._id.toString());
  return successResponse(res, 'Manager created successfully', user, 201);
});

export const createStaffMember = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.create(req.body, Role.STAFF);
  await createAuditLog(req, 'CREATE_STAFF', 'USERS', user._id.toString());
  return successResponse(res, 'Staff created successfully', user, 201);
});

export const updateUser = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.update(String(req.params.id), req.body);
  await createAuditLog(req, 'UPDATE_USER', 'USERS', String(req.params.id), null, req.body);
  return successResponse(res, 'User updated successfully', user);
});

export const deleteUser = asyncHandler(async (req: Request, res: Response) => {
  await userService.delete(String(req.params.id));
  await createAuditLog(req, 'DELETE_USER', 'USERS', String(req.params.id));
  return successResponse(res, 'User deleted successfully');
});

export const assignStore = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.assignStore(String(req.params.id), req.body.storeId);
  return successResponse(res, 'Store assigned successfully', user);
});

export const assignManager = asyncHandler(async (req: Request, res: Response) => {
  const user = await userService.assignManager(String(req.params.id), req.body.managerId);
  return successResponse(res, 'Manager assigned successfully', user);
});

export const bulkImport = asyncHandler(async (req: Request, res: Response) => {
  const result = await userService.bulkImport(req.body.users || []);
  return successResponse(res, 'Bulk import completed', result);
});

export const getEnrichedEmployees = asyncHandler(async (req: Request, res: Response) => {
  const result = await userService.getAll(req, Role.STAFF);
  const items = (result.data ?? []).map((u: any) => ({
    employee_number: u.employeeCode ?? '',
    employee_name: u.fullName ?? '',
    job_title: u.designation ?? '',
    department: u.department ?? '',
    band: '',
    email: u.email ?? '',
    mobile: u.mobile ?? '',
    role: u.role ?? '',
    role_group: 'store_staff',
    dashboard_type: 'staff',
    permissions_profile: '',
    store_id: u.storeId?.toString() ?? '',
    site_code: '',
    store_name: '',
    city: '',
    zone: '',
    state: '',
    manager_name: null,
    manager_number: null,
    login_enabled: u.status === 'ACTIVE',
    auth_type: 'otp',
    employment_status: u.status ?? '',
  }));
  return successResponse(res, 'Enriched employees fetched', {
    items,
    pagination: result.pagination,
  });
});
