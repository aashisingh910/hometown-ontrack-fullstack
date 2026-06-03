import { CourseModel } from '../modules/courses/course.model';
import { QuizModel } from '../modules/quizzes/quiz.model';
import { AssignmentModel } from '../modules/assignments/assignment.model';
import { ChecklistModel } from '../modules/checklists/checklist.model';
import { AnnouncementModel } from '../modules/announcements/announcement.model';
import { UserModel } from '../modules/users/user.model';
import { Role } from '../common/constants/roles';

export const seedLearning = async (): Promise<void> => {
  const admin = await UserModel.findOne({ role: Role.ADMIN });
  if (!admin) throw new Error('Seed admin first');
  const adminId = admin._id;

  // Courses
  const courseCount = await CourseModel.countDocuments();
  if (courseCount < 5) {
    await CourseModel.insertMany([
      { title: 'HomeTown Product Knowledge', description: 'Learn about all HomeTown furniture and home décor products', category: 'Product Training', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId, contentSections: [{ title: 'Introduction', paragraph: 'Welcome to HomeTown Product Knowledge training.', order: 1 }, { title: 'Furniture Collection', paragraph: 'Learn about our extensive furniture range including living room, bedroom and dining.', order: 2 }] },
      { title: 'Customer Service Excellence', description: 'Master customer service techniques for retail', category: 'Soft Skills', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId, contentSections: [{ title: 'Customer First Approach', paragraph: 'Always greet customers with a smile and positive attitude.', order: 1 }] },
      { title: 'Visual Merchandising Basics', description: 'Learn display and visual merchandising standards', category: 'Operations', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId, contentSections: [{ title: 'Display Standards', paragraph: 'Maintain attractive and organized product displays at all times.', order: 1 }] },
      { title: 'Store Opening & Closing Procedures', description: 'Step-by-step store opening and closing checklist', category: 'Operations', assignedRole: 'MANAGER', status: 'ACTIVE', createdBy: adminId, contentSections: [{ title: 'Opening Checklist', paragraph: 'Follow the standard store opening procedure every day.', order: 1 }] },
      { title: 'Sales Techniques for Furniture Retail', description: 'Advanced sales techniques for HomeTown staff', category: 'Sales', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId, dueDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000) },
    ]);
    console.log('  ✓ 5 courses created');
  } else { console.log('  ✓ Courses already seeded'); }

  // Quizzes
  const quizCount = await QuizModel.countDocuments();
  if (quizCount < 3) {
    await QuizModel.insertMany([
      {
        title: 'Product Knowledge Quiz', status: 'ACTIVE', createdBy: adminId, totalMarks: 10, passingMarks: 6,
        questions: [
          { questionText: 'What is the primary product category at HomeTown?', questionType: 'MCQ', options: ['Electronics', 'Furniture & Home Décor', 'Clothing', 'Groceries'], correctAnswer: 'Furniture & Home Décor', marks: 2 },
          { questionText: 'HomeTown is a brand of Praxis Home Retail.', questionType: 'TRUE_FALSE', options: ['True', 'False'], correctAnswer: 'True', marks: 1 },
          { questionText: 'Which section handles customer complaints at store level?', questionType: 'MCQ', options: ['Accounts', 'Customer Service', 'Warehouse', 'IT'], correctAnswer: 'Customer Service', marks: 2 },
        ],
      },
      {
        title: 'Customer Service Quiz', status: 'ACTIVE', createdBy: adminId, totalMarks: 5, passingMarks: 3,
        questions: [
          { questionText: 'Always greet a customer within how many seconds of entry?', questionType: 'MCQ', options: ['30 seconds', '60 seconds', '2 minutes', '5 minutes'], correctAnswer: '30 seconds', marks: 1 },
          { questionText: 'A customer complaint should be escalated if unresolved at store level.', questionType: 'TRUE_FALSE', options: ['True', 'False'], correctAnswer: 'True', marks: 1 },
        ],
      },
    ]);
    console.log('  ✓ 2 quizzes created');
  } else { console.log('  ✓ Quizzes already seeded'); }

  // Assignments
  const asgCount = await AssignmentModel.countDocuments();
  if (asgCount < 3) {
    await AssignmentModel.insertMany([
      { title: 'Monthly Store Display Report', description: 'Submit photos and notes of your store\'s display setup for this month', assignedRole: 'MANAGER', status: 'ACTIVE', createdBy: adminId, dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000) },
      { title: 'Customer Feedback Summary', description: 'Compile and submit 10 customer feedback forms collected this week', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId, dueDate: new Date(Date.now() + 5 * 24 * 60 * 60 * 1000) },
      { title: 'Festive Season Preparation Plan', description: 'Submit your store\'s festive season preparation checklist and merchandising plan', assignedRole: 'MANAGER', status: 'ACTIVE', createdBy: adminId },
    ]);
    console.log('  ✓ 3 assignments created');
  } else { console.log('  ✓ Assignments already seeded'); }

  // Checklists
  const clCount = await ChecklistModel.countDocuments();
  if (clCount < 4) {
    await ChecklistModel.insertMany([
      {
        title: 'Daily Store Opening Checklist', checklistType: 'STORE_OPENING', assignedRole: 'MANAGER', status: 'ACTIVE', createdBy: adminId,
        items: [
          { title: 'All lights and AC systems working', required: true },
          { title: 'POS systems operational', required: true },
          { title: 'Display areas clean and organized', required: true },
          { title: 'Price tags correct and visible', required: true },
          { title: 'Staff attendance marked', required: true },
        ],
      },
      {
        title: 'Display Cleanliness Checklist', checklistType: 'DISPLAY_CLEANLINESS', assignedRole: 'STAFF', status: 'ACTIVE', createdBy: adminId,
        items: [
          { title: 'Furniture displays dusted and polished', required: true },
          { title: 'Floor cleaned and mopped', required: true },
          { title: 'No visible stains or damage on display items', required: true },
        ],
      },
      {
        title: 'Safety Audit Checklist', checklistType: 'SAFETY', assignedRole: 'MANAGER', status: 'ACTIVE', createdBy: adminId,
        items: [
          { title: 'Fire exits clear and accessible', required: true },
          { title: 'Fire extinguishers in place', required: true },
          { title: 'Emergency contact list displayed', required: false },
          { title: 'First aid kit stocked', required: true },
        ],
      },
    ]);
    console.log('  ✓ 3 checklists created');
  } else { console.log('  ✓ Checklists already seeded'); }

  // Announcements
  const annCount = await AnnouncementModel.countDocuments();
  if (annCount < 4) {
    await AnnouncementModel.insertMany([
      { title: 'Diwali Mega Sale - Staff Briefing', description: 'All staff to be briefed on the upcoming Diwali mega sale offers and display guidelines. Please ensure you review the attached offer document.', type: 'FESTIVE_CAMPAIGN', priority: 'HIGH', createdBy: adminId, targetRole: 'STAFF' },
      { title: 'New POS System Training Mandatory', description: 'All store managers must complete the new POS system training by end of this month. Training modules are available on the app.', type: 'TRAINING_REMINDER', priority: 'URGENT', createdBy: adminId, targetRole: 'MANAGER' },
      { title: 'Updated Leave Policy FY 2024-25', description: 'Please note the updated leave policy effective from 1st April 2024. Key changes include revised casual leave limits and new work-from-home guidelines.', type: 'POLICY_UPDATE', priority: 'MEDIUM', createdBy: adminId },
      { title: 'New Bedroom Collection Launch', description: 'HomeTown is launching its new premium bedroom collection next week. Ensure display areas are ready and staff are trained on product features.', type: 'NEW_PRODUCT', priority: 'HIGH', createdBy: adminId, targetRole: 'STAFF' },
    ]);
    console.log('  ✓ 4 announcements created');
  } else { console.log('  ✓ Announcements already seeded'); }
};
