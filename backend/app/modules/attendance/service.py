from datetime import datetime, date, timezone
from sqlalchemy.orm import Session

from ...core.geofence import is_within_geofence
from ...core.exceptions import BadRequestException, NotFoundException
from ..stores.models import Store
from ..users.models import User
from .models import Attendance


def _get_store_for_user(user: User, db: Session) -> Store:
    if not user.store_id:
        raise BadRequestException("You are not assigned to any store")
    store = db.query(Store).filter(Store.id == user.store_id, Store.active == True).first()
    if not store:
        raise NotFoundException("Assigned store")
    return store


def check_in(user: User, latitude: float, longitude: float, accuracy: float | None,
             device_id: str | None, device_model: str | None, db: Session) -> Attendance:
    store = _get_store_for_user(user, db)

    inside, distance = is_within_geofence(latitude, longitude, store.latitude, store.longitude, store.geofence_radius_meters)
    if not inside:
        raise BadRequestException(
            f"You are {distance:.0f}m from {store.store_name}. Must be within {store.geofence_radius_meters}m to check in."
        )

    today = date.today()
    existing = db.query(Attendance).filter(
        Attendance.user_id == user.id,
        Attendance.attendance_date == today,
    ).first()

    if existing:
        if existing.check_in_time:
            raise BadRequestException("You have already checked in today")
    else:
        existing = Attendance(
            user_id=user.id,
            store_id=store.id,
            attendance_date=today,
        )
        db.add(existing)

    existing.check_in_time = datetime.now(timezone.utc)
    existing.check_in_latitude = latitude
    existing.check_in_longitude = longitude
    existing.check_in_distance_meters = distance
    existing.gps_accuracy = accuracy
    existing.device_id = device_id
    existing.device_model = device_model
    existing.status = "present"

    db.commit()
    db.refresh(existing)
    return existing


def check_out(user: User, latitude: float, longitude: float, db: Session) -> Attendance:
    today = date.today()
    record = db.query(Attendance).filter(
        Attendance.user_id == user.id,
        Attendance.attendance_date == today,
        Attendance.check_in_time.isnot(None),
    ).first()

    if not record:
        raise BadRequestException("You have not checked in today")
    if record.check_out_time:
        raise BadRequestException("You have already checked out today")

    store = _get_store_for_user(user, db)
    _, distance = is_within_geofence(latitude, longitude, store.latitude, store.longitude, store.geofence_radius_meters)

    record.check_out_time = datetime.now(timezone.utc)
    record.check_out_latitude = latitude
    record.check_out_longitude = longitude
    record.check_out_distance_meters = distance

    db.commit()
    db.refresh(record)
    return record


def get_today(user_id: str, db: Session) -> dict:
    today = date.today()
    record = db.query(Attendance).filter(
        Attendance.user_id == user_id,
        Attendance.attendance_date == today,
    ).first()

    if not record:
        return {"checked_in": False, "checked_out": False, "check_in_time": None, "check_out_time": None, "distance_meters": None, "status": None}

    tz = timezone.utc
    return {
        "checked_in": record.check_in_time is not None,
        "checked_out": record.check_out_time is not None,
        "check_in_time": record.check_in_time.strftime("%I:%M %p") if record.check_in_time else None,
        "check_out_time": record.check_out_time.strftime("%I:%M %p") if record.check_out_time else None,
        "distance_meters": record.check_in_distance_meters,
        "status": record.status,
    }


def get_history(user_id: str, db: Session, limit: int = 30) -> list[Attendance]:
    return (
        db.query(Attendance)
        .filter(Attendance.user_id == user_id)
        .order_by(Attendance.attendance_date.desc())
        .limit(limit)
        .all()
    )
