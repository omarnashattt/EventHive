from sqlalchemy import func, or_

from ..extensions import db
from ..models import (
    EVENT_CANCELLED, EVENT_SCHEDULED, REG_REGISTERED, ROLE_STUDENT, Event, Registration,
)
from ..models._common import utcnow
from ..models.event import EVENT_STATUSES
from ..utils.errors import Conflict, Forbidden, NotFound, ValidationError
from ..utils.validators import (
    clean_str, like_pattern, parse_datetime, parse_positive_int, require_json,
)
from . import notification_service
from .club_service import get_own_club

MAX_CAPACITY = 100000


def _registered_event_ids(student, event_ids):
    if not event_ids:
        return set()
    rows = (
        db.session.query(Registration.event_id)
        .filter(
            Registration.student_id == student.id,
            Registration.status == REG_REGISTERED,
            Registration.event_id.in_(event_ids),
        )
        .all()
    )
    return {r[0] for r in rows}


def _serialize(events, viewer):
    if viewer is not None and viewer.role == ROLE_STUDENT:
        mine = _registered_event_ids(viewer, [e.id for e in events])
        return [e.to_dict(is_registered=e.id in mine) for e in events]
    return [e.to_dict() for e in events]


def list_events(viewer, args):
    """Search and filter events.

    Query params: q, club_id, status, from, to, include_past, available (true/false).
    By default only scheduled events that have not ended yet are returned.
    """
    query = Event.query

    q = (args.get("q") or "").strip()
    if q:
        pattern = like_pattern(q[:100])
        query = query.filter(or_(
            Event.title.ilike(pattern, escape="\\"),
            Event.description.ilike(pattern, escape="\\"),
            Event.location.ilike(pattern, escape="\\"),
        ))

    club_id = args.get("club_id")
    if club_id:
        if not str(club_id).isdigit():
            raise ValidationError("Validation failed", {"club_id": "Must be an integer"})
        query = query.filter(Event.club_id == int(club_id))

    status = args.get("status")
    if status and status != "all":
        if status not in EVENT_STATUSES:
            raise ValidationError("Validation failed", {"status": f"Must be one of {', '.join(EVENT_STATUSES)}, all"})
        query = query.filter(Event.status == status)
    elif not status:
        query = query.filter(Event.status == EVENT_SCHEDULED)

    start = parse_datetime(args.get("from"), "from", required=False)
    end = parse_datetime(args.get("to"), "to", required=False)
    if start:
        query = query.filter(Event.start_time >= start)
    if end:
        query = query.filter(Event.start_time <= end)

    if (args.get("include_past") or "").lower() not in ("1", "true", "yes"):
        query = query.filter(Event.end_time >= utcnow())

    events = query.order_by(Event.start_time.asc(), Event.id.asc()).limit(200).all()
    if (args.get("available") or "").lower() in ("1", "true", "yes"):
        events = [e for e in events if e.registered_count() < e.capacity]
    return _serialize(events, viewer)


def list_own_events(organizer):
    """All events of the organizer's club, any status, past and future."""
    club = get_own_club(organizer)
    events = club.events.order_by(Event.start_time.desc()).all()
    return [e.to_dict() for e in events]


def get_event(event_id):
    event = db.session.get(Event, event_id)
    if event is None:
        raise NotFound("Event not found")
    return event


def get_event_for_viewer(event_id, viewer):
    return _serialize([get_event(event_id)], viewer)[0]


def locked_seat_count(event_id) -> int:
    """Current number of active registrations, read with a lock (latest committed data)."""
    return (
        db.session.query(func.count(Registration.id))
        .filter(Registration.event_id == event_id, Registration.status == REG_REGISTERED)
        .with_for_update()
        .scalar()
    )


def get_owned_event(organizer, event_id, *, lock=False):
    """Load an event and make sure it belongs to the organizer's club."""
    query = Event.query.filter_by(id=event_id)
    if lock:
        query = query.with_for_update().populate_existing()
    event = query.first()
    if event is None:
        raise NotFound("Event not found")
    if organizer.club is None or event.club_id != organizer.club.id:
        raise Forbidden("You can only manage events that belong to your club")
    return event


def _apply_fields(event, payload, *, partial):
    def present(name):
        return not partial or name in payload

    if present("title"):
        event.title = clean_str(payload.get("title"), "title", max_len=150, min_len=3)
    if "description" in payload:
        event.description = clean_str(payload.get("description"), "description", required=False, max_len=5000)
    if present("location"):
        event.location = clean_str(payload.get("location"), "location", max_len=255, min_len=2)
    if present("start_time"):
        event.start_time = parse_datetime(payload.get("start_time"), "start_time")
    if present("end_time"):
        event.end_time = parse_datetime(payload.get("end_time"), "end_time")
    if present("capacity"):
        event.capacity = parse_positive_int(payload.get("capacity"), "capacity", maximum=MAX_CAPACITY)

    if event.end_time <= event.start_time:
        raise ValidationError("Validation failed", {"end_time": "End time must be after start time"})


def create_event(organizer, payload):
    payload = require_json(payload)
    club = get_own_club(organizer)
    event = Event(club_id=club.id, status=EVENT_SCHEDULED)
    _apply_fields(event, payload, partial=False)
    if event.start_time <= utcnow():
        raise ValidationError("Validation failed", {"start_time": "Start time must be in the future"})
    db.session.add(event)
    db.session.commit()
    return event.to_dict()


def update_event(organizer, event_id, payload):
    payload = require_json(payload)
    if not payload:
        raise ValidationError("Nothing to update")
    event = get_owned_event(organizer, event_id, lock=True)
    if event.status == EVENT_CANCELLED:
        raise Conflict("Cancelled events cannot be edited")

    with db.session.no_autoflush:
        _apply_fields(event, payload, partial=True)
        registered = locked_seat_count(event.id)
    if event.capacity < registered:
        db.session.rollback()
        raise ValidationError(
            "Validation failed",
            {"capacity": f"Capacity cannot be lower than the {registered} students already registered"},
        )

    notification_service.notify(
        _registered_student_ids(event),
        "Event updated",
        f"Details for '{event.title}' have changed. Please check the latest information.",
        event.id,
    )
    db.session.commit()
    return event.to_dict()


def cancel_event(organizer, event_id):
    event = get_owned_event(organizer, event_id, lock=True)
    if event.status == EVENT_CANCELLED:
        raise Conflict("Event is already cancelled")
    event.status = EVENT_CANCELLED
    notification_service.notify(
        _registered_student_ids(event),
        "Event cancelled",
        f"'{event.title}' has been cancelled by {event.club.name}.",
        event.id,
    )
    db.session.commit()
    return event.to_dict()


def _registered_student_ids(event):
    return [r.student_id for r in event.registrations.filter_by(status=REG_REGISTERED).all()]
