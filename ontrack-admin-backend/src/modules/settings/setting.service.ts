import { settingRepository } from './setting.repository';

export class SettingService {
  async get() {
    let settings = await settingRepository.get();
    if (!settings) {
      settings = await settingRepository.upsert({
        companyName: 'HomeTown',
        appName: 'ON TRACK',
        defaultGeofenceRadiusMeters: 200,
        attendanceLateThresholdMinutes: 15,
        workingHours: { start: '09:00', end: '21:00' },
        weeklyOffRules: ['SUNDAY'],
      });
    }
    return settings;
  }
  async update(data: Record<string, unknown>) {
    return settingRepository.upsert(data as any);
  }
}
export const settingService = new SettingService();
