from ..extensions import db
from ..models import Notification
from ..utils.errors import NotFound


def notify(user_ids, title, message, event_id=None):
    """Queue notifications in the current session; the caller commits."""
    for uid in set(user_ids):
        db.session.add(Notification(user_id=uid, title=title, message=message, event_id=event_id))


def list_for_user(user, unread_only=False):
    query = Notification.query.filter_by(user_id=user.id)
    if unread_only:
        query = query.filter_by(is_read=False)
    items = query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(100).all()
    unread = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return {"items": [n.to_dict() for n in items], "unread_count": unread}


def mark_read(user, notification_id):
    # Filtering by user_id means users can only touch their own notifications.
    note = Notification.query.filter_by(id=notification_id, user_id=user.id).first()
    if note is None:
        raise NotFound("Notification not found")
    note.is_read = True
    db.session.commit()
    return note.to_dict()


def mark_all_read(user):
    updated = (
        Notification.query.filter_by(user_id=user.id, is_read=False)
        .update({"is_read": True}, synchronize_session=False)
    )
    db.session.commit()
    return {"updated": updated}
