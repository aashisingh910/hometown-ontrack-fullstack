from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from .models import Target
from .schemas import TargetOut, TargetCreate, TargetUpdate

router = APIRouter(tags=["targets"])


def _serialize(targets: list[Target]) -> list[TargetOut]:
    return [TargetOut.from_model(t) for t in targets]


@router.get("/targets/my")
def my_targets(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    targets = db.query(Target).filter(Target.user_id == current_user.id).all()
    return ApiResponse.ok(_serialize(targets))


@router.get("/targets/my/weekly")
def my_weekly(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    targets = db.query(Target).filter(
        Target.user_id == current_user.id, Target.period_type == "weekly"
    ).all()
    return ApiResponse.ok(_serialize(targets))


@router.get("/targets/my/monthly")
def my_monthly(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    today = date.today()
    month_start = today.replace(day=1).isoformat()
    targets = db.query(Target).filter(
        Target.user_id == current_user.id,
        Target.period_type == "monthly",
        Target.period_start <= today.isoformat(),
        Target.period_end >= today.isoformat(),
    ).all()
    return ApiResponse.ok(_serialize(targets))


@router.get("/targets/my/yearly")
def my_yearly(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    targets = db.query(Target).filter(
        Target.user_id == current_user.id, Target.period_type == "yearly"
    ).all()
    return ApiResponse.ok(_serialize(targets))


@router.post("/admin/targets")
def create_target(
    body: TargetCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "REGIONAL_MANAGER", "STORE_MANAGER")),
):
    target = Target(**body.model_dump(), created_by_id=current_user.id)
    db.add(target)
    db.commit()
    db.refresh(target)
    return ApiResponse.ok(TargetOut.from_model(target), "Target created")


@router.put("/admin/targets/{target_id}")
def update_target(
    target_id: str,
    body: TargetUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "REGIONAL_MANAGER", "STORE_MANAGER")),
):
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise NotFoundException("Target")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(target, field, value)
    db.commit()
    db.refresh(target)
    return ApiResponse.ok(TargetOut.from_model(target), "Target updated")
