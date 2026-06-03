from __future__ import annotations

import math
from datetime import datetime, date

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


DEFAULT_GEOFENCE_RADIUS_METERS = 200
GEOFENCE_RADIUS_METERS = DEFAULT_GEOFENCE_RADIUS_METERS
MAX_ALLOWED_GPS_ACCURACY_METERS = 100
SUSPICIOUS_GPS_ACCURACY_METERS = 250
LOCATION_JUMP_DISTANCE_METERS = 1000
LOCATION_JUMP_TIME_SECONDS = 120


def now_dt() -> datetime:
    return datetime.utcnow()


def now_iso() -> str:
    return now_dt().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def make_timestamp_id() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d-%H%M%S%f")


def sanitize_user(user: dict | None) -> dict | None:
    if not user:
        return None
    return {k: v for k, v in user.items() if k not in {"password", "password_hash"}}


def haversine_distance_meters(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    radius = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(radius * c, 2)


def read_users() -> list[dict]:
    return read_json("users.json")


def read_stores() -> list[dict]:
    return read_json("stores.json")


def read_sessions() -> list[dict]:
    return read_json("attendance_sessions.json")


def save_sessions(sessions: list[dict]) -> None:
    write_json("attendance_sessions.json", sessions)


def read_pings() -> list[dict]:
    return read_json("attendance_location_pings.json")


def save_pings(pings: list[dict]) -> None:
    write_json("attendance_location_pings.json", pings)


def read_geofence_events() -> list[dict]:
    return read_json("geofence_events.json")


def save_geofence_events(data: list[dict]) -> None:
    write_json("geofence_events.json", data)


def read_geofence_exceptions() -> list[dict]:
    return read_json("geofence_exceptions.json")


def save_geofence_exceptions(data: list[dict]) -> None:
    write_json("geofence_exceptions.json", data)


def read_geofence_audit_logs() -> list[dict]:
    return read_json("geofence_audit_logs.json")


def save_geofence_audit_logs(data: list[dict]) -> None:
    write_json("geofence_audit_logs.json", data)


def read_location_anomalies() -> list[dict]:
    return read_json("location_anomalies.json")


def save_location_anomalies(data: list[dict]) -> None:
    write_json("location_anomalies.json", data)


def get_store_by_code(store_code: str | None) -> dict | None:
    if not store_code:
        return None
    return next(
        (s for s in read_stores() if str(s.get("store_code")) == str(store_code)),
        None,
    )


def validate_staff_store(staff: dict) -> dict:
    store = get_store_by_code(staff.get("store_code"))
    if not store:
        raise HTTPException(
            status_code=400,
            detail="Store not assigned or store not found for this staff.",
        )
    if store.get("status") == "inactive":
        raise HTTPException(status_code=400, detail="Assigned store is inactive.")
    if store.get("latitude") is None or store.get("longitude") is None:
        raise HTTPException(
            status_code=400,
            detail="Store latitude/longitude not configured. Ask admin to verify store geofence.",
        )
    return store


def get_store_geofence_radius(store: dict) -> int:
    radius = (
        store.get("geofence_radius_meters")
        or store.get("radius_meters")
        or DEFAULT_GEOFENCE_RADIUS_METERS
    )
    try:
        radius = int(radius)
    except Exception:
        radius = DEFAULT_GEOFENCE_RADIUS_METERS
    if radius <= 0:
        radius = DEFAULT_GEOFENCE_RADIUS_METERS
    return radius


def calculate_geofence(staff: dict, latitude: float, longitude: float) -> dict:
    store = validate_staff_store(staff)
    store_latitude = float(store.get("latitude"))
    store_longitude = float(store.get("longitude"))
    radius = get_store_geofence_radius(store)
    distance = haversine_distance_meters(latitude, longitude, store_latitude, store_longitude)
    is_inside = distance <= radius
    return {
        "store": store,
        "store_latitude": store_latitude,
        "store_longitude": store_longitude,
        "distance_meters": distance,
        "geofence_radius_meters": radius,
        "is_inside_geofence": is_inside,
        "geofence_status": "inside" if is_inside else "outside",
    }


def evaluate_gps_quality(accuracy: float | None) -> dict:
    if accuracy is None:
        return {
            "quality": "unknown",
            "risk_level": "medium",
            "flags": ["accuracy_missing"],
            "allow_attendance": True,
        }
    if accuracy <= MAX_ALLOWED_GPS_ACCURACY_METERS:
        return {
            "quality": "good",
            "risk_level": "low",
            "flags": [],
            "allow_attendance": True,
        }
    if accuracy <= SUSPICIOUS_GPS_ACCURACY_METERS:
        return {
            "quality": "low_accuracy",
            "risk_level": "medium",
            "flags": ["low_gps_accuracy"],
            "allow_attendance": True,
        }
    return {
        "quality": "very_poor_accuracy",
        "risk_level": "high",
        "flags": ["very_poor_gps_accuracy"],
        "allow_attendance": False,
    }


def detect_location_jump(staff: dict, latitude: float, longitude: float) -> dict:
    pings = [p for p in read_pings() if p.get("staff_id") == staff.get("id")]
    if not pings:
        return {
            "is_suspicious": False,
            "distance_from_last_ping": 0,
            "seconds_from_last_ping": None,
            "message": None,
        }
    last_ping = sorted(pings, key=lambda item: item.get("created_at") or "", reverse=True)[0]
    last_lat = last_ping.get("latitude")
    last_lon = last_ping.get("longitude")
    last_time = last_ping.get("created_at")
    if last_lat is None or last_lon is None or not last_time:
        return {
            "is_suspicious": False,
            "distance_from_last_ping": 0,
            "seconds_from_last_ping": None,
            "message": None,
        }
    distance = haversine_distance_meters(float(last_lat), float(last_lon), latitude, longitude)
    try:
        last_dt = datetime.fromisoformat(last_time)
        seconds = abs((now_dt() - last_dt).total_seconds())
    except Exception:
        seconds = None
    suspicious = (
        seconds is not None
        and seconds <= LOCATION_JUMP_TIME_SECONDS
        and distance >= LOCATION_JUMP_DISTANCE_METERS
    )
    return {
        "is_suspicious": suspicious,
        "distance_from_last_ping": distance,
        "seconds_from_last_ping": seconds,
        "message": (
            f"Location jumped {distance:.0f} meters within {seconds:.0f} seconds."
            if suspicious else None
        ),
    }


def create_geofence_event(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None,
    geofence: dict,
    event_type: str,
    decision: str,
    active_session_id: str | None = None,
    flags: list[str] | None = None,
    risk_level: str = "low",
) -> dict:
    store = geofence["store"]
    event = {
        "id": f"geo-event-{staff.get('id')}-{make_timestamp_id()}",
        "event_type": event_type,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "latitude": latitude,
        "longitude": longitude,
        "accuracy": accuracy,
        "store_latitude": geofence["store_latitude"],
        "store_longitude": geofence["store_longitude"],
        "distance_meters": geofence["distance_meters"],
        "geofence_radius_meters": geofence["geofence_radius_meters"],
        "geofence_status": geofence["geofence_status"],
        "active_session_id": active_session_id,
        "decision": decision,
        "risk_level": risk_level,
        "flags": flags or [],
        "created_at": now_iso(),
    }
    events = read_geofence_events()
    events.append(event)
    save_geofence_events(events)
    return event


def create_geofence_exception(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None,
    geofence: dict,
    exception_type: str,
    severity: str,
    message: str,
) -> dict:
    store = geofence["store"]
    exception = {
        "id": f"geo-exception-{staff.get('id')}-{make_timestamp_id()}",
        "exception_type": exception_type,
        "severity": severity,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "latitude": latitude,
        "longitude": longitude,
        "accuracy": accuracy,
        "distance_meters": geofence["distance_meters"],
        "geofence_radius_meters": geofence["geofence_radius_meters"],
        "geofence_status": geofence["geofence_status"],
        "message": message,
        "status": "open",
        "reviewed_by": None,
        "reviewed_by_name": None,
        "reviewed_at": None,
        "manager_remarks": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    exceptions = read_geofence_exceptions()
    exceptions.append(exception)
    save_geofence_exceptions(exceptions)
    return exception


def create_location_anomaly(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None,
    geofence: dict,
    anomaly: dict,
) -> dict:
    store = geofence["store"]
    record = {
        "id": f"location-anomaly-{staff.get('id')}-{make_timestamp_id()}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "latitude": latitude,
        "longitude": longitude,
        "accuracy": accuracy,
        "distance_meters": geofence["distance_meters"],
        "geofence_status": geofence["geofence_status"],
        "anomaly_type": "location_jump",
        "distance_from_last_ping": anomaly.get("distance_from_last_ping"),
        "seconds_from_last_ping": anomaly.get("seconds_from_last_ping"),
        "message": anomaly.get("message"),
        "status": "open",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    anomalies = read_location_anomalies()
    anomalies.append(record)
    save_location_anomalies(anomalies)
    return record


def get_active_session_for_staff(staff_id: str) -> dict | None:
    return next(
        (
            s for s in reversed(read_sessions())
            if s.get("staff_id") == staff_id
            and s.get("status") == "checked_in"
            and s.get("check_in_time")
            and not s.get("check_out_time")
        ),
        None,
    )


def update_session(session_id: str, update_data: dict) -> dict:
    sessions = read_sessions()
    idx = next((i for i, s in enumerate(sessions) if s.get("id") == session_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Attendance session not found")
    updated = {**sessions[idx], **update_data, "updated_at": now_iso()}
    sessions[idx] = updated
    save_sessions(sessions)
    return updated


def calculate_duration_minutes(check_in_time: str, check_out_time: str) -> int:
    try:
        check_in = datetime.fromisoformat(check_in_time)
        check_out = datetime.fromisoformat(check_out_time)
        return max(int((check_out - check_in).total_seconds() / 60), 0)
    except Exception:
        return 0


def save_location_ping(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None,
    geofence: dict,
    active_session_id: str | None,
    action_taken: str,
) -> dict:
    store = geofence["store"]
    ping = {
        "id": f"ping-{staff.get('id')}-{make_timestamp_id()}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "latitude": latitude,
        "longitude": longitude,
        "accuracy": accuracy,
        "store_latitude": geofence["store_latitude"],
        "store_longitude": geofence["store_longitude"],
        "distance_meters": geofence["distance_meters"],
        "geofence_radius_meters": geofence["geofence_radius_meters"],
        "is_inside_geofence": geofence["is_inside_geofence"],
        "geofence_status": geofence["geofence_status"],
        "active_session_id": active_session_id,
        "action_taken": action_taken,
        "created_at": now_iso(),
    }
    pings = read_pings()
    pings.append(ping)
    save_pings(pings)
    return ping


def get_next_session_number_for_day(staff_id: str, attendance_date: str) -> int:
    sessions = read_sessions()
    return sum(
        1 for s in sessions
        if s.get("staff_id") == staff_id and s.get("attendance_date") == attendance_date
    ) + 1


def check_in_staff(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None = None,
    remarks: str | None = None,
) -> dict:
    geofence = calculate_geofence(staff, latitude, longitude)
    gps_quality = evaluate_gps_quality(accuracy)

    if not gps_quality["allow_attendance"]:
        save_location_ping(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            active_session_id=None,
            action_taken="manual_checkin_blocked_low_accuracy",
        )
        create_geofence_event(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            event_type="manual_checkin_blocked",
            decision="manual_checkin_blocked_low_accuracy",
            active_session_id=None,
            flags=gps_quality["flags"],
            risk_level=gps_quality["risk_level"],
        )
        create_geofence_exception(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            exception_type="manual_checkin_very_poor_accuracy",
            severity="high",
            message="Manual check-in blocked because GPS accuracy is very poor.",
        )
        raise HTTPException(
            status_code=400,
            detail={
                "message": "GPS accuracy is too poor for attendance. Please move to an open area and try again.",
                "accuracy": accuracy,
                "required_accuracy_meters": SUSPICIOUS_GPS_ACCURACY_METERS,
            },
        )

    if not geofence["is_inside_geofence"]:
        save_location_ping(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            active_session_id=None,
            action_taken="check_in_blocked_outside_geofence",
        )
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"You are outside the {geofence['geofence_radius_meters']}m store geofence. Check-in is not allowed.",
                "distance_meters": geofence["distance_meters"],
                "allowed_radius_meters": geofence["geofence_radius_meters"],
                "geofence_status": geofence["geofence_status"],
            },
        )

    active_session = get_active_session_for_staff(staff.get("id"))
    if active_session:
        raise HTTPException(
            status_code=400,
            detail="You are already checked in. Please check out first.",
        )

    store = geofence["store"]
    current_time = now_iso()
    attendance_date = today_iso()
    session_number = get_next_session_number_for_day(staff.get("id"), attendance_date)
    is_auto = bool(remarks and "Auto check-in" in remarks)
    session = {
        "id": f"att-{staff.get('id')}-{make_timestamp_id()}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "attendance_date": attendance_date,
        "session_number": session_number,
        "session_label": f"Session {session_number}",
        "check_in_time": current_time,
        "check_in_latitude": latitude,
        "check_in_longitude": longitude,
        "check_in_accuracy": accuracy,
        "check_in_distance_meters": geofence["distance_meters"],
        "check_in_geofence_status": geofence["geofence_status"],
        "gps_quality": gps_quality["quality"],
        "gps_flags": gps_quality["flags"],
        "check_out_time": None,
        "check_out_latitude": None,
        "check_out_longitude": None,
        "check_out_accuracy": None,
        "check_out_distance_meters": None,
        "check_out_geofence_status": None,
        "total_minutes": 0,
        "total_hours": 0,
        "status": "checked_in",
        "source": "expo_location",
        "auto_checkin": is_auto,
        "auto_checkout": False,
        "remarks": remarks,
        "created_at": current_time,
        "updated_at": current_time,
    }

    sessions = read_sessions()
    sessions.append(session)
    save_sessions(sessions)

    save_location_ping(
        staff=staff,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        geofence=geofence,
        active_session_id=session["id"],
        action_taken="checked_in",
    )

    return {
        "message": "Checked in successfully.",
        "session": session,
        "gps_quality": gps_quality,
        "geofence": {
            "distance_meters": geofence["distance_meters"],
            "allowed_radius_meters": geofence["geofence_radius_meters"],
            "status": geofence["geofence_status"],
        },
    }


def check_out_staff(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None = None,
    remarks: str | None = None,
    auto_checkout: bool = False,
) -> dict:
    active_session = get_active_session_for_staff(staff.get("id"))
    if not active_session:
        raise HTTPException(status_code=400, detail="No active check-in session found.")

    geofence = calculate_geofence(staff, latitude, longitude)
    gps_quality = evaluate_gps_quality(accuracy)
    current_time = now_iso()
    total_minutes = calculate_duration_minutes(active_session.get("check_in_time"), current_time)

    updated_session = update_session(
        active_session["id"],
        {
            "check_out_time": current_time,
            "check_out_latitude": latitude,
            "check_out_longitude": longitude,
            "check_out_accuracy": accuracy,
            "check_out_distance_meters": geofence["distance_meters"],
            "check_out_geofence_status": geofence["geofence_status"],
            "checkout_gps_quality": gps_quality["quality"],
            "checkout_gps_flags": gps_quality["flags"],
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60, 2),
            "status": "checked_out",
            "auto_checkout": auto_checkout,
            "checkout_remarks": remarks,
        },
    )

    save_location_ping(
        staff=staff,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        geofence=geofence,
        active_session_id=active_session["id"],
        action_taken="auto_checked_out" if auto_checkout else "checked_out",
    )

    create_geofence_event(
        staff=staff,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        geofence=geofence,
        event_type="auto_checkout" if auto_checkout else "manual_checkout",
        decision="auto_checked_out" if auto_checkout else "checked_out",
        active_session_id=active_session["id"],
        flags=gps_quality["flags"],
        risk_level=gps_quality["risk_level"],
    )

    dynamic_radius = geofence["geofence_radius_meters"]
    return {
        "message": (
            f"Auto checkout completed because you moved outside the {dynamic_radius}m geofence."
            if auto_checkout
            else "Checked out successfully."
        ),
        "session": updated_session,
        "gps_quality": gps_quality,
        "geofence": {
            "distance_meters": geofence["distance_meters"],
            "allowed_radius_meters": dynamic_radius,
            "status": geofence["geofence_status"],
        },
    }


def location_ping_staff(
    staff: dict,
    latitude: float,
    longitude: float,
    accuracy: float | None = None,
) -> dict:
    geofence = calculate_geofence(staff, latitude, longitude)
    gps_quality = evaluate_gps_quality(accuracy)
    active_session = get_active_session_for_staff(staff.get("id"))
    dynamic_radius = geofence["geofence_radius_meters"]

    if not gps_quality["allow_attendance"]:
        save_location_ping(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            active_session_id=active_session.get("id") if active_session else None,
            action_taken="ping_blocked_very_poor_accuracy",
        )
        create_geofence_event(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            event_type="ping_blocked",
            decision="blocked_very_poor_gps_accuracy",
            active_session_id=active_session.get("id") if active_session else None,
            flags=gps_quality["flags"],
            risk_level=gps_quality["risk_level"],
        )
        create_geofence_exception(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            exception_type="ping_very_poor_accuracy",
            severity="high",
            message="Location ping blocked because GPS accuracy is very poor.",
        )
        return {
            "is_inside_geofence": geofence["is_inside_geofence"],
            "geofence_status": geofence["geofence_status"],
            "distance_meters": geofence["distance_meters"],
            "allowed_radius_meters": dynamic_radius,
            "active_session": active_session,
            "action_taken": "ping_blocked_very_poor_accuracy",
            "gps_quality": gps_quality,
            "auto_checkin_result": None,
            "auto_checkout_result": None,
        }

    jump = detect_location_jump(staff, latitude, longitude)
    if jump["is_suspicious"]:
        create_location_anomaly(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            anomaly=jump,
        )

    if gps_quality["quality"] == "low_accuracy":
        create_geofence_exception(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            exception_type="ping_low_accuracy",
            severity="medium",
            message=f"Location ping recorded with low GPS accuracy ({accuracy}m).",
        )

    action_taken = "none"
    auto_checkin_result = None
    auto_checkout_result = None

    # Case 1: Active session + outside geofence → auto checkout (highest priority)
    if active_session and not geofence["is_inside_geofence"]:
        auto_checkout_result = check_out_staff(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            remarks=f"Auto checkout: user moved outside {dynamic_radius}m store geofence.",
            auto_checkout=True,
        )
        action_taken = "auto_checked_out"
        create_geofence_event(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            event_type="auto_checkout",
            decision="auto_checked_out_outside_geofence",
            active_session_id=active_session.get("id"),
            flags=gps_quality["flags"],
            risk_level=gps_quality["risk_level"],
        )
        return {
            "is_inside_geofence": False,
            "geofence_status": geofence["geofence_status"],
            "distance_meters": geofence["distance_meters"],
            "allowed_radius_meters": dynamic_radius,
            "active_session": None,
            "action_taken": action_taken,
            "gps_quality": gps_quality,
            "auto_checkin_result": None,
            "auto_checkout_result": auto_checkout_result,
        }

    # Case 2: No active session + inside geofence → auto check-in
    if geofence["is_inside_geofence"] and not active_session:
        auto_checkin_result = check_in_staff(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            remarks=f"Auto check-in: user entered {dynamic_radius}m store geofence.",
        )
        action_taken = "auto_checked_in"
        new_session_id = (
            auto_checkin_result.get("session", {}).get("id")
            if auto_checkin_result else None
        )
        create_geofence_event(
            staff=staff,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            geofence=geofence,
            event_type="auto_checkin",
            decision="auto_checked_in_inside_geofence",
            active_session_id=new_session_id,
            flags=gps_quality["flags"],
            risk_level=gps_quality["risk_level"],
        )
        return {
            "is_inside_geofence": True,
            "geofence_status": geofence["geofence_status"],
            "distance_meters": geofence["distance_meters"],
            "allowed_radius_meters": dynamic_radius,
            "active_session": auto_checkin_result.get("session") if auto_checkin_result else None,
            "action_taken": action_taken,
            "gps_quality": gps_quality,
            "auto_checkin_result": auto_checkin_result,
            "auto_checkout_result": None,
        }

    # Case 3: Active session + inside, or no session + outside → save ping only
    save_location_ping(
        staff=staff,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        geofence=geofence,
        active_session_id=active_session.get("id") if active_session else None,
        action_taken=action_taken,
    )
    create_geofence_event(
        staff=staff,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        geofence=geofence,
        event_type="location_ping",
        decision="ping_recorded",
        active_session_id=active_session.get("id") if active_session else None,
        flags=gps_quality["flags"],
        risk_level=gps_quality["risk_level"],
    )

    return {
        "is_inside_geofence": geofence["is_inside_geofence"],
        "geofence_status": geofence["geofence_status"],
        "distance_meters": geofence["distance_meters"],
        "allowed_radius_meters": dynamic_radius,
        "active_session": active_session,
        "action_taken": action_taken,
        "gps_quality": gps_quality,
        "auto_checkin_result": None,
        "auto_checkout_result": None,
    }


def is_valid_attendance_session(session: dict) -> bool:
    if not session.get("id"):
        return False
    if not session.get("staff_id") and not session.get("employee_code"):
        return False
    if not session.get("check_in_time"):
        return False
    if session.get("status") not in ("checked_in", "checked_out"):
        return False
    return True


def normalize_attendance_session(session: dict) -> dict:
    return {
        "id": session.get("id"),
        "staff_id": session.get("staff_id"),
        "employee_code": session.get("employee_code"),
        "staff_name": session.get("staff_name"),
        "store_id": session.get("store_id"),
        "store_code": session.get("store_code"),
        "store_name": session.get("store_name"),
        "manager_id": session.get("manager_id"),
        "manager_name": session.get("manager_name"),
        "attendance_date": session.get("attendance_date"),
        "session_number": session.get("session_number"),
        "session_label": (
            session.get("session_label")
            or (f"Session {session.get('session_number')}" if session.get("session_number") else "Session")
        ),
        "check_in_time": session.get("check_in_time"),
        "check_in_latitude": session.get("check_in_latitude"),
        "check_in_longitude": session.get("check_in_longitude"),
        "check_in_accuracy": session.get("check_in_accuracy"),
        "check_in_distance_meters": session.get("check_in_distance_meters"),
        "check_in_geofence_status": session.get("check_in_geofence_status"),
        "check_out_time": session.get("check_out_time"),
        "check_out_latitude": session.get("check_out_latitude"),
        "check_out_longitude": session.get("check_out_longitude"),
        "check_out_accuracy": session.get("check_out_accuracy"),
        "check_out_distance_meters": session.get("check_out_distance_meters"),
        "check_out_geofence_status": session.get("check_out_geofence_status"),
        "total_minutes": int(session.get("total_minutes") or 0),
        "total_hours": float(session.get("total_hours") or 0),
        "status": session.get("status"),
        "source": session.get("source") or "expo_location",
        "auto_checkin": bool(session.get("auto_checkin")),
        "auto_checkout": bool(session.get("auto_checkout")),
        "remarks": session.get("remarks"),
        "checkout_remarks": session.get("checkout_remarks"),
        "created_at": session.get("created_at"),
        "updated_at": session.get("updated_at"),
    }


def _staff_info(staff: dict) -> dict:
    return {
        "id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "full_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
    }


def get_my_attendance(staff: dict) -> dict:
    sessions = read_sessions()
    my_sessions = sorted(
        [
            normalize_attendance_session(s)
            for s in sessions
            if (
                s.get("staff_id") == staff.get("id")
                or str(s.get("employee_code")) == str(staff.get("employee_code"))
            )
            and is_valid_attendance_session(s)
        ],
        key=lambda s: s.get("check_in_time") or "",
        reverse=True,
    )
    active_session = next(
        (s for s in my_sessions if s.get("status") == "checked_in" and not s.get("check_out_time")),
        None,
    )
    return {
        "staff": _staff_info(staff),
        "active_session": active_session,
        "total_sessions": len(my_sessions),
        "sessions": my_sessions,
    }


def get_my_monthly_attendance(staff: dict, year: int, month: int) -> dict:
    sessions = read_sessions()
    prefix = f"{year}-{month:02d}"
    my_sessions = sorted(
        [
            normalize_attendance_session(s)
            for s in sessions
            if (
                s.get("staff_id") == staff.get("id")
                or str(s.get("employee_code")) == str(staff.get("employee_code"))
            )
            and is_valid_attendance_session(s)
            and str(s.get("attendance_date") or s.get("check_in_time") or "").startswith(prefix)
        ],
        key=lambda s: s.get("check_in_time") or "",
        reverse=True,
    )
    total_minutes = sum(s.get("total_minutes") or 0 for s in my_sessions)
    return {
        "year": year,
        "month": month,
        "staff": _staff_info(staff),
        "summary": {
            "total_sessions": len(my_sessions),
            "completed_sessions": sum(1 for s in my_sessions if s.get("status") == "checked_out"),
            "open_sessions": sum(1 for s in my_sessions if s.get("status") == "checked_in"),
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60, 2),
            "auto_checkin_count": sum(1 for s in my_sessions if s.get("auto_checkin")),
            "auto_checkout_count": sum(1 for s in my_sessions if s.get("auto_checkout")),
        },
        "sessions": my_sessions,
    }


def get_staff_day_summary(staff: dict, attendance_date: str) -> dict:
    sessions = read_sessions()
    day_sessions = sorted(
        [
            s for s in sessions
            if (
                s.get("staff_id") == staff.get("id")
                or str(s.get("employee_code")) == str(staff.get("employee_code"))
            )
            and s.get("attendance_date") == attendance_date
        ],
        key=lambda s: s.get("check_in_time") or "",
    )
    active_session = next(
        (s for s in day_sessions if s.get("status") == "checked_in" and not s.get("check_out_time")),
        None,
    )
    total_minutes = sum(int(s.get("total_minutes") or 0) for s in day_sessions if s.get("status") == "checked_out")
    check_ins = [s.get("check_in_time") for s in day_sessions if s.get("check_in_time")]
    check_outs = [s.get("check_out_time") for s in day_sessions if s.get("check_out_time")]
    return {
        "attendance_date": attendance_date,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "total_sessions": len(day_sessions),
        "completed_sessions": sum(1 for s in day_sessions if s.get("status") == "checked_out"),
        "open_sessions": sum(1 for s in day_sessions if s.get("status") == "checked_in"),
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "first_check_in": min(check_ins) if check_ins else None,
        "last_check_out": max(check_outs) if check_outs else None,
        "auto_checkin_count": sum(1 for s in day_sessions if s.get("auto_checkin") is True),
        "auto_checkout_count": sum(1 for s in day_sessions if s.get("auto_checkout") is True),
        "active_session": active_session,
        "sessions": day_sessions,
    }


def get_manager_employee_day_summary(manager: dict, staff_id: str, attendance_date: str) -> dict:
    users = read_users()
    staff = next((u for u in users if u.get("id") == staff_id and u.get("role") == "STAFF"), None)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    if str(staff.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This staff does not belong to your store.")
    return get_staff_day_summary(staff=staff, attendance_date=attendance_date)


def get_manager_attendance_today(manager: dict) -> dict:
    sessions = read_sessions()
    users = read_users()
    today = today_iso()
    team = [
        u for u in users
        if u.get("role") == "STAFF"
        and str(u.get("store_code")) == str(manager.get("store_code"))
        and u.get("status") == "active"
    ]
    today_sessions = [
        s for s in sessions
        if str(s.get("store_code")) == str(manager.get("store_code"))
        and s.get("attendance_date") == today
    ]
    checked_in_staff = {s.get("staff_id") for s in today_sessions if s.get("check_in_time")}
    return {
        "date": today,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "team_count": len(team),
        "present_count": len(checked_in_staff),
        "absent_count": max(len(team) - len(checked_in_staff), 0),
        "sessions": today_sessions,
    }


def get_manager_monthly_attendance(manager: dict, year: int, month: int) -> dict:
    sessions = read_sessions()
    prefix = f"{year}-{month:02d}"
    store_sessions = [
        s for s in sessions
        if str(s.get("store_code")) == str(manager.get("store_code"))
        and str(s.get("attendance_date") or "").startswith(prefix)
    ]
    total_minutes = sum(int(s.get("total_minutes") or 0) for s in store_sessions)
    return {
        "year": year,
        "month": month,
        "store_code": manager.get("store_code"),
        "total_sessions": len(store_sessions),
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "sessions": store_sessions,
    }


def get_manager_employee_attendance(manager: dict, staff_id: str) -> dict:
    users = read_users()
    staff = next(
        (u for u in users if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    if str(staff.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(
            status_code=403,
            detail="This staff does not belong to your store.",
        )
    return get_my_attendance(staff)


def get_admin_attendance_all() -> list[dict]:
    return sorted(
        read_sessions(),
        key=lambda s: s.get("check_in_time") or "",
        reverse=True,
    )


def get_admin_attendance_today() -> dict:
    today = today_iso()
    today_sessions = [s for s in read_sessions() if s.get("attendance_date") == today]
    return {
        "date": today,
        "total_sessions": len(today_sessions),
        "sessions": today_sessions,
    }


def get_admin_attendance_monthly(year: int, month: int) -> dict:
    prefix = f"{year}-{month:02d}"
    month_sessions = [
        s for s in read_sessions()
        if str(s.get("attendance_date") or "").startswith(prefix)
    ]
    total_minutes = sum(int(s.get("total_minutes") or 0) for s in month_sessions)
    return {
        "year": year,
        "month": month,
        "total_sessions": len(month_sessions),
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "sessions": month_sessions,
    }


# ── Geofence review APIs ───────────────────────────────────────────────────────

def get_manager_geofence_events(
    manager: dict,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    store_code = str(manager.get("store_code"))
    events = [e for e in read_geofence_events() if str(e.get("store_code")) == store_code]
    if date_from:
        events = [e for e in events if str(e.get("created_at", "")) >= date_from]
    if date_to:
        events = [e for e in events if str(e.get("created_at", "")) <= date_to + "T23:59:59"]
    return sorted(events, key=lambda e: e.get("created_at") or "", reverse=True)


def get_manager_geofence_exceptions(manager: dict, status: str | None = None) -> list[dict]:
    store_code = str(manager.get("store_code"))
    exceptions = [e for e in read_geofence_exceptions() if str(e.get("store_code")) == store_code]
    if status:
        exceptions = [e for e in exceptions if e.get("status") == status]
    return sorted(exceptions, key=lambda e: e.get("created_at") or "", reverse=True)


def get_manager_location_anomalies(manager: dict, status: str | None = None) -> list[dict]:
    store_code = str(manager.get("store_code"))
    anomalies = [a for a in read_location_anomalies() if str(a.get("store_code")) == store_code]
    if status:
        anomalies = [a for a in anomalies if a.get("status") == status]
    return sorted(anomalies, key=lambda a: a.get("created_at") or "", reverse=True)


def review_geofence_exception(manager: dict, exception_id: str, payload: dict) -> dict:
    exceptions = read_geofence_exceptions()
    idx = next((i for i, e in enumerate(exceptions) if e.get("id") == exception_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Geofence exception not found")
    exc = exceptions[idx]
    if str(exc.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This exception does not belong to your store.")
    updated = {
        **exc,
        "status": payload.get("status", "reviewed"),
        "manager_remarks": payload.get("manager_remarks"),
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": now_iso(),
        "updated_at": now_iso(),
    }
    exceptions[idx] = updated
    save_geofence_exceptions(exceptions)
    return updated


def review_location_anomaly(manager: dict, anomaly_id: str, payload: dict) -> dict:
    anomalies = read_location_anomalies()
    idx = next((i for i, a in enumerate(anomalies) if a.get("id") == anomaly_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Location anomaly not found")
    anomaly = anomalies[idx]
    if str(anomaly.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This anomaly does not belong to your store.")
    updated = {
        **anomaly,
        "status": payload.get("status", "reviewed"),
        "manager_remarks": payload.get("manager_remarks"),
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": now_iso(),
        "updated_at": now_iso(),
    }
    anomalies[idx] = updated
    save_location_anomalies(anomalies)
    return updated


def get_admin_geofence_events(
    store_code: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    events = read_geofence_events()
    if store_code:
        events = [e for e in events if str(e.get("store_code")) == str(store_code)]
    if date_from:
        events = [e for e in events if str(e.get("created_at", "")) >= date_from]
    if date_to:
        events = [e for e in events if str(e.get("created_at", "")) <= date_to + "T23:59:59"]
    return sorted(events, key=lambda e: e.get("created_at") or "", reverse=True)


def get_admin_geofence_exceptions(store_code: str | None = None, status: str | None = None) -> list[dict]:
    exceptions = read_geofence_exceptions()
    if store_code:
        exceptions = [e for e in exceptions if str(e.get("store_code")) == str(store_code)]
    if status:
        exceptions = [e for e in exceptions if e.get("status") == status]
    return sorted(exceptions, key=lambda e: e.get("created_at") or "", reverse=True)


def get_admin_location_anomalies(store_code: str | None = None, status: str | None = None) -> list[dict]:
    anomalies = read_location_anomalies()
    if store_code:
        anomalies = [a for a in anomalies if str(a.get("store_code")) == str(store_code)]
    if status:
        anomalies = [a for a in anomalies if a.get("status") == status]
    return sorted(anomalies, key=lambda a: a.get("created_at") or "", reverse=True)


def get_admin_geofence_summary() -> dict:
    events = read_geofence_events()
    exceptions = read_geofence_exceptions()
    anomalies = read_location_anomalies()
    return {
        "total_events": len(events),
        "total_exceptions": len(exceptions),
        "open_exceptions": sum(1 for e in exceptions if e.get("status") == "open"),
        "reviewed_exceptions": sum(1 for e in exceptions if e.get("status") == "reviewed"),
        "high_severity_exceptions": sum(1 for e in exceptions if e.get("severity") == "high"),
        "total_anomalies": len(anomalies),
        "open_anomalies": sum(1 for a in anomalies if a.get("status") == "open"),
        "reviewed_anomalies": sum(1 for a in anomalies if a.get("status") == "reviewed"),
    }
