import { TicketModel } from '../modules/tickets/ticket.model';
import { UserModel } from '../modules/users/user.model';
import { StoreModel } from '../modules/stores/store.model';
import { Role } from '../common/constants/roles';

const TICKET_TYPES = ['ATTENDANCE_ISSUE', 'TRAINING_ISSUE', 'TARGET_ISSUE', 'CUSTOMER_COMPLAINT', 'STORE_MAINTENANCE', 'IT_SUPPORT', 'POS_ISSUE', 'PRODUCT_AVAILABILITY'];
const PRIORITIES = ['LOW', 'MEDIUM', 'HIGH', 'URGENT'];
const STATUSES = ['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'];

const TICKET_TITLES: Record<string, string[]> = {
  ATTENDANCE_ISSUE: ['Late check-in not updated', 'Attendance correction needed', 'Geofence not working'],
  TRAINING_ISSUE: ['Cannot access course module', 'Quiz not submitting', 'Training video not loading'],
  TARGET_ISSUE: ['Monthly target seems incorrect', 'Sales data mismatch', 'Target not updated for last month'],
  CUSTOMER_COMPLAINT: ['Customer unhappy with delivery', 'Product quality issue raised', 'Refund request pending'],
  STORE_MAINTENANCE: ['AC not working in store', 'Broken display shelf', 'Lighting issue in section 3'],
  IT_SUPPORT: ['POS system down', 'Internet connectivity issue', 'Printer not working'],
  POS_ISSUE: ['Payment terminal error', 'Barcode scanner issue', 'POS software crash'],
  PRODUCT_AVAILABILITY: ['Out of stock item on display', 'Inventory mismatch', 'Missing product in warehouse'],
};

const randomFrom = <T>(arr: T[]): T => arr[Math.floor(Math.random() * arr.length)];

export const seedTickets = async (): Promise<void> => {
  const count = await TicketModel.countDocuments();
  if (count > 20) { console.log('  ✓ Tickets already seeded'); return; }

  const managers = await UserModel.find({ role: Role.MANAGER, status: 'ACTIVE' } as any).limit(20);
  const stores = await StoreModel.find({ status: 'ACTIVE' } as any).limit(20);
  if (!managers.length || !stores.length) throw new Error('Seed users and stores first');

  const tickets = Array.from({ length: 30 }, (_, i) => {
    const type = randomFrom(TICKET_TYPES);
    const titles = TICKET_TITLES[type];
    return {
      title: randomFrom(titles),
      description: `Ticket raised by store team regarding ${type.toLowerCase().replace(/_/g, ' ')}. Please review and resolve at the earliest.`,
      ticketType: type,
      priority: randomFrom(PRIORITIES),
      status: randomFrom(STATUSES),
      raisedBy: managers[i % managers.length]._id,
      storeId: stores[i % stores.length]._id,
      comments: [],
      attachments: [],
    };
  });

  await TicketModel.insertMany(tickets);
  console.log(`  ✓ 30 tickets created`);
};
