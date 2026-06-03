from sqlalchemy.orm import Session


def send_notification(
    db: Session,
    user_id: str,
    title: str,
    message: str,
    notification_type: str = "general",
    deep_link: str | None = None,
) -> None:
    from app.modules.notifications.models import Notification
    n = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        deep_link=deep_link,
    )
    db.add(n)


def get_store_manager_id(store_id: str | None, db: Session) -> str | None:
    if not store_id:
        return None
    from app.modules.users.models import User
    mgr = db.query(User).filter(
        User.store_id == store_id,
        User.role == "STORE_MANAGER",
        User.status == "active",
    ).first()
    return mgr.id if mgr else None
