from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from .core.config import settings, UPLOAD_PATH
from .core.json_store import append_item, read_json
from .core.database import Base, engine
from .core.exceptions import AppException, app_exception_handler, generic_exception_handler
from .core.audit import AuditLog  # noqa: F401 — ensures audit_logs table is created
from .modules.drafts.models import FormDraft  # noqa: F401 — ensures form_drafts table is created
from .modules.shifts.models import ShiftDuty  # noqa: F401 — ensures shift_duties table is created
from .modules.auth.router import router as auth_router
from .modules.users.router import router as users_router
from .modules.stores.router import router as stores_router
from .modules.attendance.router import router as attendance_router
from .modules.assignments.router import router as assignments_router
from .modules.quizzes.router import router as quizzes_router
from .modules.certificates.router import router as certificates_router
from .modules.documents.router import router as documents_router
from .modules.targets.router import router as targets_router
from .modules.notifications.router import router as notifications_router
from .modules.learning_paths.router import router as learning_paths_router
from .modules.todos.router import router as todos_router
from .modules.reminders.router import router as reminders_router
from .modules.alerts.router import router as alerts_router
from .modules.manager.router import router as manager_router
from .modules.drafts.router import router as drafts_router
from .modules.shifts.router import router as shifts_router
from .routers.staff_dashboard import router as staff_dashboard_router
from .routers.manager_team import router as manager_team_router
from .routers.manager_dashboard import router as manager_dashboard_router
from .routers.assignments import router as manager_assignments_router
from .routers.targets import router as json_targets_router
from .routers.attendance import router as json_attendance_router
from .routers.attendance_analytics import router as attendance_analytics_router
from .routers.documents import router as json_documents_router
from .routers.tickets import router as json_tickets_router
from .routers.communications import router as json_communications_router
from .routers.quizzes import router as json_quizzes_router
from .routers.courses import router as json_courses_router
from .routers.checklists import router as json_checklists_router
from .routers.approvals import router as json_approvals_router
from .routers.skills import router as json_skills_router
from .routers.performance_alerts import router as performance_alerts_router
from .routers.coaching import router as coaching_router
from .routers.rewards import router as rewards_router
from .routers.reports import router as reports_router
from .routers.notifications import router as json_notifications_router
from .routers.audit_logs import router as audit_logs_router
from .routers.admin_stores import router as admin_stores_router
from .routers.admin_store_management import router as admin_store_management_router
from .routers.admin_managers import router as admin_managers_router
from .routers.admin_manager_management import router as admin_manager_management_router
from .routers.admin_employee_management import router as admin_employee_management_router
from .routers.admin_employee_validation import router as admin_employee_validation_router
from .routers.team_mapping import router as team_mapping_router
from .routers.employee_profiles import router as employee_profiles_router
from .routers.admin_permissions import router as admin_permissions_router
from .routers.admin_dashboard import router as admin_dashboard_router
from .routers.attendance_control import router as attendance_control_router
from .routers.weekly_off import router as weekly_off_router
from .routers.role_classification import router as role_classification_router
from .routers.target_action_engine import router as target_action_engine_router
from .routers.geofence import router as geofence_router
from .routers.sales_engine import router as sales_engine_router
from .routers.incentives import router as incentives_router
from .routers.course_generator import router as course_generator_router
from .routers.course_analytics import router as course_analytics_router
from .routers.achievements import router as achievements_router
from .routers.role_assignments import router as role_assignments_router
from .routers.role_courses import router as role_courses_router
from .routers.skill_matrix import router as skill_matrix_router
from .routers.manager_tasks import router as manager_tasks_router
from .routers.awards import router as awards_router
from .routers.certificates import router as json_certificates_router
from .routers.insights import router as insights_router
from .routers.festivals import router as festivals_router
from .routers.production import router as production_router
from .routers.admin_attendance_live import router as admin_attendance_live_router
from .routers.admin_teams import router as admin_teams_router
from .routers.admin_targets import router as admin_targets_router
from .routers.admin_target_control import router as admin_target_control_router
from .routers.admin_store_conversions import router as admin_store_conversions_router
from .routers.admin_reports import router as admin_reports_router
from .routers.admin_command_center import router as admin_command_center_router
from .routers.admin_notices import router as admin_notices_router
from .routers.admin_data_api import router as admin_data_api_router
from .routers.admin_insights_actions import router as admin_insights_actions_router

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)

# Always include common dev origins so browsers don't get surprise CORS blocks.
DEV_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]
if settings.CORS_ORIGINS == "*":
    origins = ["*"]
else:
    origins = list({o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()})

# Combine with dev origins for explicit allow (keeps credentials working).
# When wildcard is set we still add dev origins so allow_credentials can be True.
explicit_origins = list({*DEV_ORIGINS, *([] if origins == ["*"] else origins)})

app.add_middleware(
    CORSMiddleware,
    allow_origins=explicit_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
    expose_headers=["Content-Disposition"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_PATH)), name="uploads")

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

PREFIX = "/api/v1"
app.include_router(auth_router, prefix=PREFIX)
app.include_router(users_router, prefix=PREFIX)
app.include_router(stores_router, prefix=PREFIX)
app.include_router(attendance_router, prefix=PREFIX)
app.include_router(manager_assignments_router, prefix=PREFIX, tags=["Manager Assignments"])
app.include_router(assignments_router, prefix=PREFIX)
app.include_router(json_targets_router, prefix=PREFIX, tags=["Targets JSON"])
app.include_router(json_attendance_router, prefix=PREFIX, tags=["Attendance"])
app.include_router(attendance_analytics_router, prefix=PREFIX, tags=["Attendance Analytics"])
app.include_router(json_quizzes_router, prefix=PREFIX, tags=["Quizzes JSON"])
app.include_router(quizzes_router, prefix=PREFIX)
app.include_router(json_courses_router, prefix=PREFIX, tags=["Course LMS"])
app.include_router(json_checklists_router, prefix=PREFIX, tags=["Checklists JSON"])
app.include_router(json_approvals_router, prefix=PREFIX, tags=["Approvals"])
app.include_router(json_skills_router, prefix=PREFIX, tags=["Skills JSON"])
app.include_router(performance_alerts_router, prefix=PREFIX, tags=["Performance Alerts"])
app.include_router(coaching_router, prefix=PREFIX, tags=["Coaching"])
app.include_router(rewards_router, prefix=PREFIX, tags=["Rewards"])
app.include_router(reports_router, prefix=PREFIX, tags=["Reports"])
app.include_router(json_notifications_router, prefix=PREFIX, tags=["Notifications JSON"])
app.include_router(audit_logs_router, prefix=PREFIX, tags=["Audit Logs"])
app.include_router(certificates_router, prefix=PREFIX)
app.include_router(json_documents_router, prefix=PREFIX, tags=["Documents JSON"])
app.include_router(documents_router, prefix=PREFIX)
app.include_router(json_tickets_router, prefix=PREFIX, tags=["Tickets JSON"])
app.include_router(json_communications_router, prefix=PREFIX, tags=["Communications JSON"])
app.include_router(targets_router, prefix=PREFIX)
app.include_router(notifications_router, prefix=PREFIX)
app.include_router(learning_paths_router, prefix=PREFIX)
app.include_router(todos_router, prefix=PREFIX)
app.include_router(reminders_router, prefix=PREFIX)
app.include_router(alerts_router, prefix=PREFIX)
app.include_router(manager_router, prefix=PREFIX)
app.include_router(drafts_router, prefix=PREFIX)
app.include_router(shifts_router, prefix=PREFIX)
app.include_router(staff_dashboard_router, prefix=PREFIX)
app.include_router(manager_team_router, prefix=PREFIX, tags=["Manager Team"])
app.include_router(manager_dashboard_router, prefix=PREFIX, tags=["Manager Dashboard"])
app.include_router(admin_data_api_router, prefix=PREFIX, tags=["Admin Data API"])
app.include_router(admin_insights_actions_router, prefix=PREFIX, tags=["Admin Insights Actions"])
app.include_router(admin_store_management_router, prefix=PREFIX, tags=["Admin Store Management"])
app.include_router(admin_stores_router, prefix=PREFIX, tags=["Stores JSON"])
app.include_router(admin_manager_management_router, prefix=PREFIX, tags=["Admin Manager Management"])
app.include_router(admin_managers_router, prefix=PREFIX)
app.include_router(admin_employee_management_router, prefix=PREFIX, tags=["Admin Employee Management"])
app.include_router(admin_employee_validation_router, prefix=PREFIX, tags=["Employee Validation"])
app.include_router(team_mapping_router, prefix=PREFIX, tags=["Team Mapping"])
app.include_router(employee_profiles_router, prefix=PREFIX, tags=["Employee Profiles"])
app.include_router(admin_permissions_router, prefix=PREFIX)
app.include_router(admin_dashboard_router, prefix=PREFIX, tags=["Admin Dashboard"])
app.include_router(attendance_control_router, prefix=PREFIX, tags=["Attendance Control & Leave Approval"])
app.include_router(weekly_off_router, prefix=PREFIX, tags=["Weekly-off Intelligence"])
app.include_router(role_classification_router, prefix=PREFIX, tags=["Role Classification"])
app.include_router(target_action_engine_router, prefix=PREFIX, tags=["Target Action Engine"])
app.include_router(geofence_router, prefix=PREFIX, tags=["Geofence Review"])
app.include_router(sales_engine_router, prefix=PREFIX, tags=["Sales Orders Achievement Engine"])
app.include_router(incentives_router, prefix=PREFIX, tags=["Incentives and Earnings"])
app.include_router(course_generator_router, prefix=PREFIX, tags=["Course Generator"])
app.include_router(course_analytics_router, prefix=PREFIX, tags=["Course Analytics"])
app.include_router(achievements_router, prefix=PREFIX, tags=["Achievements"])
app.include_router(role_assignments_router, prefix=PREFIX, tags=["Role-based Assignments"])
app.include_router(role_courses_router, prefix=PREFIX, tags=["Role-based Courses"])
app.include_router(skill_matrix_router, prefix=PREFIX, tags=["Skill Matrix & Coaching"])
app.include_router(manager_tasks_router, prefix=PREFIX, tags=["Manager Tasks & Duties"])
app.include_router(awards_router, prefix=PREFIX, tags=["Awards and Badges"])
app.include_router(json_certificates_router, prefix=PREFIX, tags=["Certificates"])
app.include_router(insights_router, prefix=PREFIX, tags=["Insights Engine"])
app.include_router(festivals_router, prefix=PREFIX, tags=["Indian Festival Readiness"])
app.include_router(production_router, prefix=PREFIX, tags=["Production Testing"])
app.include_router(admin_attendance_live_router, prefix=PREFIX, tags=["Admin Attendance Live"])
app.include_router(admin_teams_router, prefix=PREFIX)
app.include_router(admin_targets_router, prefix=PREFIX)
app.include_router(admin_target_control_router, prefix=PREFIX, tags=["Admin Target Control"])
app.include_router(admin_store_conversions_router, prefix=PREFIX)
app.include_router(admin_reports_router, prefix=PREFIX)
app.include_router(admin_command_center_router, prefix=PREFIX)
app.include_router(admin_notices_router, prefix=PREFIX)


@app.get("/")
def root():
    return {"message": f"{settings.APP_NAME} is running", "docs": "/docs", "env": settings.ENVIRONMENT}


@app.get("/health")
def health():
    return {"status": "ok", "message": "Backend connected successfully"}


@app.get("/api/v1/health")
def health_v1():
    return {"status": "ok", "message": "Backend connected successfully"}


@app.get("/api/v1/")
def api_root():
    return {"message": f"{settings.APP_NAME} is running", "docs": "/docs", "env": settings.ENVIRONMENT}


@app.get("/api/v1/storage-health")
def storage_health():
    test_item = append_item(
        "storage_health",
        {"message": "Storage working", "status": "ok"},
        id_prefix="health",
    )
    items = read_json("storage_health")
    return {
        "status": "ok",
        "message": "JSON storage is working",
        "last_item": test_item,
        "total_items": len(items),
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)
