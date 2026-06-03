import { SettingModel } from '../modules/settings/setting.model';

export const seedSettings = async (): Promise<void> => {
  const count = await SettingModel.countDocuments();
  if (count > 0) { console.log('  ✓ Settings already seeded'); return; }

  await SettingModel.create({
    companyName: 'HomeTown / Praxis Home Retail',
    appName: 'ON TRACK',
    defaultGeofenceRadiusMeters: 200,
    attendanceLateThresholdMinutes: 15,
    workingHours: { start: '09:00', end: '21:00' },
    weeklyOffRules: ['SUNDAY'],
    notificationPreferences: {
      attendanceAlerts: true,
      leaveRequests: true,
      ticketUpdates: true,
      targetAchievements: true,
      courseCompletions: true,
      documentApprovals: true,
    },
    rolePermissions: {
      MANAGER: [
        'VIEW_ATTENDANCE', 'MANAGE_ATTENDANCE', 'VIEW_LEAVES', 'MANAGE_LEAVES',
        'VIEW_TARGETS', 'VIEW_COURSES', 'VIEW_ASSIGNMENTS', 'VIEW_CHECKLISTS',
        'VIEW_ANNOUNCEMENTS', 'RAISE_TICKETS', 'UPLOAD_DOCUMENTS',
      ],
      STAFF: [
        'VIEW_ATTENDANCE', 'APPLY_LEAVE', 'VIEW_TARGETS',
        'VIEW_COURSES', 'TAKE_QUIZZES', 'SUBMIT_ASSIGNMENTS',
        'SUBMIT_CHECKLISTS', 'VIEW_ANNOUNCEMENTS', 'RAISE_TICKETS',
      ],
    },
  });

  console.log('  ✓ Default settings created');
};
