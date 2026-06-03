import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so Alembic can detect them
from app.core.database import Base
from app.modules.auth.models import OtpRecord, RefreshToken
from app.modules.users.models import User
from app.modules.stores.models import Region, Store
from app.modules.attendance.models import Attendance
from app.modules.assignments.models import Assignment, AssignmentSubmission
from app.modules.courses.models import Course, CourseModule, CourseLesson, LessonProgress, CourseAssignment, CourseProgress
from app.modules.quizzes.models import Quiz, QuizQuestion, QuizOption, QuizAttempt
from app.modules.certificates.models import Certificate
from app.modules.documents.models import Document
from app.modules.targets.models import Target
from app.modules.notifications.models import Notification
from app.modules.learning_paths.models import LearningPath, LearningPathCourse, LearningPathEnrollment
from app.modules.todos.models import Todo
from app.modules.reminders.models import Reminder
from app.modules.alerts.models import Alert
from app.modules.manager.models import Announcement, AnnouncementAcknowledgement, Ticket, TicketComment

target_metadata = Base.metadata

db_url = os.getenv("DATABASE_URL", config.get_main_option("sqlalchemy.url"))
if db_url:
    config.set_main_option("sqlalchemy.url", db_url)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
