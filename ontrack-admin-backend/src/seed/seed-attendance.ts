import { AttendanceModel } from '../modules/attendance/attendance.model';
import { UserModel } from '../modules/users/user.model';
import { Role } from '../common/constants/roles';
import { AttendanceStatus } from '../common/constants/status';

const randomStatus = (): AttendanceStatus => {
  const r = Math.random();
  if (r < 0.70) return AttendanceStatus.PRESENT;
  if (r < 0.80) return AttendanceStatus.ABSENT;
  if (r < 0.88) return AttendanceStatus.LATE;
  if (r < 0.93) return AttendanceStatus.HALF_DAY;
  if (r < 0.97) return AttendanceStatus.WEEK_OFF;
  return AttendanceStatus.LEAVE;
};

export const seedAttendance = async (): Promise<void> => {
  const count = await AttendanceModel.countDocuments();
  if (count > 500) { console.log('  ✓ Attendance already seeded'); return; }

  const staff = await UserModel.find({ role: Role.STAFF, status: 'ACTIVE' } as any).limit(50);
  if (!staff.length) throw new Error('Seed users first');

  const records = [];
  const today = new Date();

  for (let dayOffset = 29; dayOffset >= 0; dayOffset--) {
    const date = new Date(today);
    date.setDate(date.getDate() - dayOffset);
    date.setHours(0, 0, 0, 0);

    for (const user of staff) {
      const status = randomStatus();
      const checkInHour = 9 + (status === AttendanceStatus.LATE ? Math.floor(Math.random() * 2) + 1 : 0);
      const checkIn = new Date(date);
      checkIn.setHours(checkInHour, Math.floor(Math.random() * 60), 0);
      const checkOut = new Date(date);
      checkOut.setHours(21, Math.floor(Math.random() * 60), 0);

      records.push({
        userId: user._id,
        storeId: user.storeId,
        date,
        sessions: status === AttendanceStatus.PRESENT || status === AttendanceStatus.LATE ? [{
          checkInTime: checkIn,
          checkOutTime: checkOut,
          checkInLatitude: 18.5 + Math.random(),
          checkInLongitude: 73.5 + Math.random(),
        }] : [],
        status,
        totalWorkingMinutes: status === AttendanceStatus.PRESENT ? 480 : status === AttendanceStatus.HALF_DAY ? 240 : 0,
        correctionStatus: 'NONE',
      });
    }
  }

  await AttendanceModel.insertMany(records);
  console.log(`  ✓ ${records.length} attendance records created (50 staff × 30 days)`);
};
