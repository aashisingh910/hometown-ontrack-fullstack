"""
Seed script — inserts all development data into the database.
Run from backend/ directory:
    python -m app.scripts.seed
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine, Base
from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.stores.models import Region, Store
from app.modules.courses.models import Course, CourseModule, CourseLesson, LessonProgress, CourseAssignment, CourseProgress
from app.modules.quizzes.models import Quiz, QuizQuestion, QuizOption
from app.modules.assignments.models import Assignment
from app.modules.targets.models import Target
from app.modules.notifications.models import Notification
from app.modules.learning_paths.models import LearningPath, LearningPathCourse, LearningPathEnrollment
from app.modules.todos.models import Todo
from app.modules.reminders.models import Reminder
from app.modules.alerts.models import Alert

Base.metadata.create_all(bind=engine)

db: Session = SessionLocal()


def clean():
    for model in [Alert, Reminder, Todo, LearningPathEnrollment, LearningPathCourse, LearningPath,
                  Notification, Target, Assignment, QuizOption, QuizQuestion, Quiz,
                  LessonProgress, CourseModule, CourseLesson, CourseProgress, CourseAssignment, Course,
                  Store, Region, User]:
        db.query(model).delete()
    db.commit()
    print("Cleaned existing seed data.")


def seed():
    clean()

    # --- Region ---
    region = Region(id="reg_001", name="West India", code="WEST", active=True)
    db.add(region)

    # --- Store ---
    store = Store(
        id="store_001", store_code="HT-MUM-001",
        store_name="HomeTown Mumbai Thane",
        address="Thane West, Mumbai", city="Mumbai", state="Maharashtra", pincode="400601",
        region_id="reg_001", latitude=19.2183, longitude=72.9781,
        geofence_radius_meters=150, active=True,
    )
    db.add(store)

    # --- Users ---
    staff = User(
        id="user_staff_001", employee_code="HT-STF-1001",
        full_name="Priya Sharma", mobile="9876543210",
        email="staff@hometown.com", role="STORE_STAFF",
        designation="Senior Sales Associate", department="Furniture Sales",
        store_id="store_001", region_id="reg_001",
        date_of_joining="2023-04-01", status="active",
        preferred_language="en",
        bio="Passionate about furniture and customer service.",
        password_hash=hash_password("staff@123"),
    )
    db.add(staff)

    manager = User(
        id="user_mgr_001", employee_code="HT-MGR-1001",
        full_name="Rahul Mehta", mobile="9876543211",
        email="manager@hometown.com", role="STORE_MANAGER",
        designation="Store Manager", department="Store Operations",
        store_id="store_001", region_id="reg_001",
        date_of_joining="2021-08-15", status="active",
        password_hash=hash_password("manager@123"),
    )
    db.add(manager)
    db.commit()

    # --- Courses + Modules + Lessons ---
    courses_data = [
        ("c_001", "HomeTown Brand Induction", "Complete introduction to HomeTown's brand, values, products, and store operations.", "Brand & Culture", "beginner", 45, 70, True, 100.0, "completed"),
        ("c_002", "Furniture Product Knowledge", "Deep dive into HomeTown's furniture categories: sofas, beds, wardrobes, dining sets.", "Product Knowledge", "beginner", 60, 70, True, 100.0, "completed"),
        ("c_003", "Sofa Selling Masterclass", "Advanced sofa sales techniques: needs analysis, fabric knowledge, upselling.", "Sales Training", "intermediate", 90, 75, True, 60.0, "in_progress"),
        ("c_004", "Mattress Recommendation Training", "Sleep science basics, mattress types, and customer consultation techniques.", "Product Knowledge", "intermediate", 75, 75, True, 0.0, "not_started"),
        ("c_005", "Modular Kitchen Basics", "Intro to modular kitchen categories, configurations, and lead generation.", "Product Knowledge", "intermediate", 80, 70, True, 0.0, "not_started"),
        ("c_006", "Customer Service Excellence", "World-class customer service: greeting, probing, complaints, post-sale follow-up.", "Customer Handling", "beginner", 55, 70, True, 100.0, "completed"),
        ("c_007", "Visual Merchandising Standards", "HomeTown VM guidelines: display norms, planogram, lighting, seasonal themes.", "Store Operations", "beginner", 40, 70, False, 100.0, "completed"),
        ("c_008", "Home Decor Styling Guide", "Color theory, styling trends, and helping customers create cohesive decor looks.", "Styling & Design", "beginner", 50, 70, False, 0.0, "not_started"),
    ]

    for c_id, title, desc, cat, diff, dur, pass_sc, cert, prog, stat in courses_data:
        course = Course(id=c_id, title=title, description=desc, category=cat, difficulty_level=diff,
                        estimated_duration_minutes=dur, passing_score=pass_sc, certificate_enabled=cert)
        db.add(course)
        db.add(CourseAssignment(course_id=c_id, user_id="user_staff_001"))

        started_at = datetime.now(timezone.utc) - timedelta(days=30) if stat != "not_started" else None
        completed_at = datetime.now(timezone.utc) - timedelta(days=5) if stat == "completed" else None
        db.add(CourseProgress(user_id="user_staff_001", course_id=c_id, progress_percentage=prog,
                              status=stat, started_at=started_at, completed_at=completed_at))

    db.commit()

    # --- Course Modules + Lessons for Sofa Selling Masterclass (c_003) ---
    mod1 = CourseModule(id="mod_c3_1", course_id="c_003", title="Understanding Customer Needs", sort_order=1)
    mod2 = CourseModule(id="mod_c3_2", course_id="c_003", title="Sofa Product Mastery", sort_order=2)
    mod3 = CourseModule(id="mod_c3_3", course_id="c_003", title="Closing the Sale", sort_order=3)
    db.add_all([mod1, mod2, mod3])
    db.flush()

    lessons = [
        CourseLesson(id="les_c3_1", module_id="mod_c3_1", course_id="c_003", title="Greeting and First Impression", lesson_type="text", content="Learn the art of the perfect greeting. First impressions set the tone for the entire customer journey...", duration_minutes=5, sort_order=1, is_mandatory=True),
        CourseLesson(id="les_c3_2", module_id="mod_c3_1", course_id="c_003", title="Probing Questions Technique", lesson_type="text", content="Ask open-ended questions to understand budget, lifestyle, and preferences. Use the SPIN selling framework...", duration_minutes=8, sort_order=2, is_mandatory=True),
        CourseLesson(id="les_c3_3", module_id="mod_c3_2", course_id="c_003", title="Sofa Fabric Guide", lesson_type="text", content="Microfiber, velvet, linen, leather — each fabric has unique properties. Match fabric to customer lifestyle...", duration_minutes=10, sort_order=1, is_mandatory=True),
        CourseLesson(id="les_c3_4", module_id="mod_c3_2", course_id="c_003", title="Frame and Cushion Quality", lesson_type="text", content="Solid wood vs engineered wood frames. High-resilience foam vs memory foam cushions...", duration_minutes=8, sort_order=2, is_mandatory=True),
        CourseLesson(id="les_c3_5", module_id="mod_c3_2", course_id="c_003", title="Sectional vs Regular Sofas", lesson_type="text", content="When to recommend a sectional vs a regular sofa. Space calculation tips...", duration_minutes=6, sort_order=3, is_mandatory=True),
        CourseLesson(id="les_c3_6", module_id="mod_c3_3", course_id="c_003", title="Upselling Techniques", lesson_type="text", content="Upselling to premium range. Add-ons: cushions, sofa cover, stain protection plans...", duration_minutes=7, sort_order=1, is_mandatory=True),
        CourseLesson(id="les_c3_7", module_id="mod_c3_3", course_id="c_003", title="Handling Objections", lesson_type="text", content="Price objection: 'It's too expensive.' Space objection: 'Too big for my room.'...", duration_minutes=8, sort_order=2, is_mandatory=True),
        CourseLesson(id="les_c3_8", module_id="mod_c3_3", course_id="c_003", title="Closing the Deal", lesson_type="text", content="Assumptive close, urgency close, choice close techniques. How to ask for the billing...", duration_minutes=6, sort_order=3, is_mandatory=True),
    ]
    db.add_all(lessons)

    # Mark first 4 lessons completed for Priya (60% progress = 5/8 rounded)
    for les_id in ["les_c3_1", "les_c3_2", "les_c3_3", "les_c3_4", "les_c3_5"]:
        db.add(LessonProgress(user_id="user_staff_001", course_id="c_003", lesson_id=les_id,
                               completed=True, completed_at=datetime.now(timezone.utc) - timedelta(days=10)))

    # Modules for Furniture Product Knowledge (c_002)
    mod4 = CourseModule(id="mod_c2_1", course_id="c_002", title="Sofa & Seating", sort_order=1)
    mod5 = CourseModule(id="mod_c2_2", course_id="c_002", title="Beds & Mattresses", sort_order=2)
    db.add_all([mod4, mod5])
    db.flush()

    db.add_all([
        CourseLesson(id="les_c2_1", module_id="mod_c2_1", course_id="c_002", title="Sofa Categories Overview", lesson_type="text", content="Two-seater, three-seater, L-shaped, recliner, sofa-cum-bed...", duration_minutes=8, sort_order=1, is_mandatory=True),
        CourseLesson(id="les_c2_2", module_id="mod_c2_1", course_id="c_002", title="Material & Fabric Types", lesson_type="text", content="Fabric, leatherette, full leather. Pros and cons of each...", duration_minutes=6, sort_order=2, is_mandatory=True),
        CourseLesson(id="les_c2_3", module_id="mod_c2_2", course_id="c_002", title="Mattress Types", lesson_type="text", content="Bonnell spring, pocket spring, memory foam, latex...", duration_minutes=8, sort_order=1, is_mandatory=True),
        CourseLesson(id="les_c2_4", module_id="mod_c2_2", course_id="c_002", title="Bed Frame Styles", lesson_type="text", content="Platform bed, storage bed, upholstered headboard, canopy bed...", duration_minutes=6, sort_order=2, is_mandatory=True),
    ])

    # All c_002 lessons completed
    for les_id in ["les_c2_1", "les_c2_2", "les_c2_3", "les_c2_4"]:
        db.add(LessonProgress(user_id="user_staff_001", course_id="c_002", lesson_id=les_id,
                               completed=True, completed_at=datetime.now(timezone.utc) - timedelta(days=20)))

    db.commit()

    # --- Quizzes ---
    qz1 = Quiz(id="qz_001", course_id="c_002", title="Furniture Product Knowledge Quiz",
               description="Test your knowledge of HomeTown furniture categories.", time_limit_minutes=10, passing_score=70, max_attempts=3)
    db.add(qz1)

    q1 = QuizQuestion(id="q1_001", quiz_id="qz_001", question_text="Which wood type is most durable for outdoor furniture?", question_type="single_choice", marks=10, sort_order=1)
    db.add(q1)
    for i, (txt, correct) in enumerate([("Teak", True), ("Pine", False), ("MDF", False), ("Plywood", False)]):
        db.add(QuizOption(question_id="q1_001", option_text=txt, is_correct=correct, sort_order=i))

    q2 = QuizQuestion(id="q1_002", quiz_id="qz_001", question_text="What does 'sectional sofa' mean?", question_type="single_choice", marks=10, sort_order=2)
    db.add(q2)
    for i, (txt, correct) in enumerate([("A 2-seater sofa", False), ("An L-shaped modular sofa", True), ("A reclinable sofa", False), ("A wall-mounted sofa", False)]):
        db.add(QuizOption(question_id="q1_002", option_text=txt, is_correct=correct, sort_order=i))

    q3 = QuizQuestion(id="q1_003", quiz_id="qz_001", question_text="Memory foam was originally developed by NASA.", question_type="true_false", marks=10, sort_order=3)
    db.add(q3)
    for i, (txt, correct) in enumerate([("True", True), ("False", False)]):
        db.add(QuizOption(question_id="q1_003", option_text=txt, is_correct=correct, sort_order=i))

    q4 = QuizQuestion(id="q1_004", quiz_id="qz_001", question_text="Which fabric is easiest to clean?", question_type="single_choice", marks=10, sort_order=4)
    db.add(q4)
    for i, (txt, correct) in enumerate([("Velvet", False), ("Microfiber", True), ("Linen", False), ("Cotton", False)]):
        db.add(QuizOption(question_id="q1_004", option_text=txt, is_correct=correct, sort_order=i))

    q5 = QuizQuestion(id="q1_005", quiz_id="qz_001", question_text="Standard HomeTown sofa warranty duration?", question_type="single_choice", marks=10, sort_order=5)
    db.add(q5)
    for i, (txt, correct) in enumerate([("1 year", False), ("2 years", False), ("3 years", True), ("5 years", False)]):
        db.add(QuizOption(question_id="q1_005", option_text=txt, is_correct=correct, sort_order=i))

    qz2 = Quiz(id="qz_002", course_id="c_003", title="Sofa Sales Quiz",
               description="Test your sofa sales techniques and product knowledge.", time_limit_minutes=8, passing_score=75, max_attempts=3)
    db.add(qz2)

    for i, (txt, correct) in enumerate([("Show the most expensive product", False), ("Greet and probe for needs", True), ("Offer a discount immediately", False), ("Show the latest catalogue", False)]):
        db.add(QuizOption(question_id="q2_001", option_text=txt, is_correct=correct, sort_order=i))

    q6 = QuizQuestion(id="q2_001", quiz_id="qz_002", question_text="Which selling technique should you use first with a new customer?", question_type="single_choice", marks=10, sort_order=1)
    db.add(q6)

    q7 = QuizQuestion(id="q2_002", quiz_id="qz_002", question_text="Upselling means suggesting a cheaper alternative.", question_type="true_false", marks=10, sort_order=2)
    db.add(q7)
    for i, (txt, correct) in enumerate([("True", False), ("False", True)]):
        db.add(QuizOption(question_id="q2_002", option_text=txt, is_correct=correct, sort_order=i))

    db.commit()

    # --- Learning Path ---
    lp = LearningPath(
        id="lp_001",
        title="Sofa Sales Mastery Path",
        description="Complete journey from brand induction to becoming a certified Sofa Sales Expert.",
        category="Sales Training",
    )
    db.add(lp)
    db.flush()

    for i, course_id in enumerate(["c_001", "c_002", "c_003"], start=1):
        db.add(LearningPathCourse(learning_path_id="lp_001", course_id=course_id, sort_order=i))

    db.add(LearningPathEnrollment(
        learning_path_id="lp_001", user_id="user_staff_001", status="in_progress"
    ))
    db.commit()

    # --- Assignments ---
    today_str = date.today().isoformat()
    next_week = (date.today() + timedelta(days=7)).isoformat()
    three_days = (date.today() + timedelta(days=3)).isoformat()

    assignments_data = [
        ("asgn_001", "Upload Sofa Display Photo", "Take a clear photo of the sofa section display and upload it for manager review.", "high", "image", three_days, "assigned"),
        ("asgn_002", "Submit Competitor Price Check", "Visit 2 nearby furniture stores and record their sofa prices in the provided PDF format.", "urgent", "pdf", today_str, "in_progress"),
        ("asgn_003", "Customer Interaction Report", "Fill the weekly customer interaction report for the last 7 days.", "medium", "text", next_week, "in_progress"),
        ("asgn_004", "Visual Merchandising Checklist", "Complete the VM checklist for the Sofa section as per planogram.", "medium", "text", next_week, "submitted"),
        ("asgn_005", "Modular Kitchen Lead Sheet", "Collect and submit details of at least 3 Modular Kitchen enquiries this week.", "low", "text", next_week, "assigned"),
    ]

    for a_id, title, desc, priority, a_type, due, status in assignments_data:
        db.add(Assignment(
            id=a_id, title=title, description=desc, priority=priority, assignment_type=a_type,
            due_date=due, assigned_by_id="user_mgr_001", assigned_by_name="Rahul Mehta",
            assigned_to_user_id="user_staff_001", status=status,
        ))
    db.commit()

    # --- Targets ---
    period_start_w = date.today() - timedelta(days=date.today().weekday())
    period_end_w = period_start_w + timedelta(days=6)
    period_start_m = date.today().replace(day=1)
    next_month = (period_start_m.replace(month=period_start_m.month % 12 + 1, day=1)
                  if period_start_m.month < 12 else period_start_m.replace(year=period_start_m.year + 1, month=1, day=1))
    period_end_m = next_month - timedelta(days=1)
    year_start = date(date.today().year, 1, 1)
    year_end = date(date.today().year, 12, 31)

    targets_data = [
        ("tgt_w1", "sales", "sales_amount", "Sofas", "weekly", period_start_w.isoformat(), period_end_w.isoformat(), 80000, 52000, "INR"),
        ("tgt_w2", "sales", "sales_amount", "Mattresses", "weekly", period_start_w.isoformat(), period_end_w.isoformat(), 40000, 41000, "INR"),
        ("tgt_w3", "leads", "leads_generated", "Modular Kitchen", "weekly", period_start_w.isoformat(), period_end_w.isoformat(), 5, 2, ""),
        ("tgt_m1", "revenue", "sales_amount", "Overall Revenue", "monthly", period_start_m.isoformat(), period_end_m.isoformat(), 450000, 285000, "INR"),
        ("tgt_m2", "training", "training_completion", "Course Completion", "monthly", period_start_m.isoformat(), period_end_m.isoformat(), 5, 3, ""),
        ("tgt_m3", "attendance", "attendance_percentage", "Attendance", "monthly", period_start_m.isoformat(), period_end_m.isoformat(), 95, 91, "%"),
        ("tgt_y1", "revenue", "sales_amount", "Annual Revenue", "yearly", year_start.isoformat(), year_end.isoformat(), 5400000, 3120000, "INR"),
        ("tgt_y2", "certificates", "assignment_completion", "Certifications", "yearly", year_start.isoformat(), year_end.isoformat(), 10, 4, ""),
    ]

    from app.modules.targets.models import Target
    for t_id, t_type, metric, cat, period, p_start, p_end, t_val, a_val, unit in targets_data:
        db.add(Target(id=t_id, user_id="user_staff_001", store_id="store_001", region_id="reg_001",
                      target_type=t_type, metric_type=metric, category=cat, period_type=period,
                      period_start=p_start, period_end=p_end, target_value=t_val, achieved_value=a_val,
                      unit=unit, status="in_progress", created_by_id="user_mgr_001"))
    db.commit()

    # --- Todos ---
    todos_data = [
        ("todo_001", "Complete Sofa Selling Module 3", "Finish the 'Closing the Sale' module lessons", "high", (date.today() + timedelta(days=2)).isoformat(), "pending", "course", "c_003"),
        ("todo_002", "Submit Competitor Price Check PDF", "Due today - urgent submission needed", "urgent", date.today().isoformat(), "in_progress", "assignment", "asgn_002"),
        ("todo_003", "Prepare VM Section Display", "Rearrange sofa section as per planogram before tomorrow", "medium", (date.today() + timedelta(days=1)).isoformat(), "pending", "personal", None),
        ("todo_004", "Call 3 Modular Kitchen Leads", "Follow up on leads collected last week", "medium", (date.today() + timedelta(days=3)).isoformat(), "pending", "target", "tgt_w3"),
        ("todo_005", "Review Mattress Training", "Pre-read before the training session on Friday", "low", (date.today() + timedelta(days=5)).isoformat(), "pending", "course", "c_004"),
    ]

    for t_id, title, desc, priority, due, status, todo_type, entity_id in todos_data:
        db.add(Todo(
            id=t_id, user_id="user_staff_001", title=title, description=desc,
            priority=priority, due_date=due, status=status, todo_type=todo_type,
            related_entity_type=todo_type if entity_id else None,
            related_entity_id=entity_id,
            created_by_id="user_staff_001", assigned_to_id="user_staff_001",
        ))
    db.commit()

    # --- Reminders ---
    now = datetime.now(timezone.utc)
    reminders_data = [
        ("rem_001", "Sofa Sales Quiz Due", "Complete your Sofa Sales Quiz before end of week to unlock your certificate.", "quiz_pending", "quiz", "qz_002", now + timedelta(hours=2)),
        ("rem_002", "Competitor Price Check Overdue", "Your PDF submission is overdue. Submit immediately.", "assignment_due", "assignment", "asgn_002", now + timedelta(minutes=30)),
        ("rem_003", "Monthly Target Check", "You're at 63% of your monthly revenue target. 7 days left.", "target", "target", "tgt_m1", now + timedelta(days=1)),
        ("rem_004", "Mattress Training Reminder", "Start your Mattress Recommendation Training this week.", "course_due", "course", "c_004", now + timedelta(days=3)),
    ]

    for r_id, title, msg, r_type, entity_type, entity_id, remind_at in reminders_data:
        db.add(Reminder(
            id=r_id, user_id="user_staff_001", title=title, message=msg,
            reminder_type=r_type, related_entity_type=entity_type,
            related_entity_id=entity_id, remind_at=remind_at,
        ))
    db.commit()

    # --- Alerts ---
    alerts_data = [
        ("alert_001", "Assignment Overdue", "Competitor Price Check PDF was due today and is not yet submitted.", "assignment_overdue", "critical", "assignment", "asgn_002"),
        ("alert_002", "Monthly Target Behind", "You are at 63% of your monthly revenue target with 7 days remaining. Action required.", "low_target", "high", "target", "tgt_m1"),
        ("alert_003", "Quiz Not Attempted", "Sofa Sales Quiz has not been attempted. Course certificate will not be issued without it.", "course_deadline", "medium", "quiz", "qz_002"),
    ]

    for a_id, title, msg, a_type, severity, entity_type, entity_id in alerts_data:
        db.add(Alert(
            id=a_id, user_id="user_staff_001", title=title, message=msg,
            alert_type=a_type, severity=severity,
            related_entity_type=entity_type, related_entity_id=entity_id,
        ))
    db.commit()

    # --- Notifications ---
    notif_data = [
        ("notif_001", "New Assignment", "Upload Sofa Display Photo has been assigned to you.", "assignment", False),
        ("notif_002", "Course Due Tomorrow", "Sofa Selling Masterclass quiz is due tomorrow. Complete it to earn your certificate.", "course", False),
        ("notif_003", "Certificate Generated", "Your Customer Service Excellence certificate is ready to download.", "certificate", True),
        ("notif_004", "Monthly Target Updated", "Your May 2026 revenue target has been updated to Rs.4,50,000.", "target", True),
        ("notif_005", "Attendance Reminder", "You have not checked in today. Please mark your attendance.", "attendance", True),
        ("notif_006", "Quiz Pending", "Mattress Recommendation Quiz is now available.", "general", False),
        ("notif_007", "Assignment Approved", "Your Customer Interaction Report has been approved by your manager.", "assignment", True),
        ("notif_008", "Learning Path Enrolled", "You have been enrolled in Sofa Sales Mastery Path.", "course", True),
    ]

    base_time = datetime.now(timezone.utc)
    for i, (n_id, title, msg, n_type, is_read) in enumerate(notif_data):
        db.add(Notification(
            id=n_id, user_id="user_staff_001", title=title, message=msg,
            notification_type=n_type, is_read=is_read,
            created_at=base_time - timedelta(hours=i * 6),
        ))

    db.commit()
    db.close()
    print("Seed complete!")
    print("   Staff login (OTP): mobile=9876543210, OTP=123456")
    print("   Manager login (OTP): mobile=9876543211, OTP=123456")
    print("   Staff login (email/password): staff@hometown.com / staff@123")
    print("   Manager login (email/password): manager@hometown.com / manager@123")


if __name__ == "__main__":
    seed()
