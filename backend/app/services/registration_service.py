"""Event registration with duplicate and capacity protection.

Concurrency: the event row is locked with SELECT ... FOR UPDATE, so two students
racing for the last seat are serialized by MySQL/InnoDB. Every read inside that
critical section is also a locking read. Under InnoDB's default REPEATABLE READ,
a plain SELECT would read from the snapshot taken at the transaction's first read
(when the auth middleware loaded the user) and miss seats committed meanwhile.
The UNIQUE (event_id, student_id) constraint is the final guard against duplicates.
"""
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import EVENT_SCHEDULED, REG_CANCELLED, REG_REGISTERED, Event, Registration
from ..models._common import utcnow
from ..utils.errors import Conflict, NotFound, ValidationError
from . import notification_service
from .event_service import get_owned_event, locked_seat_count


def _lock_event(event_id):
    event = (
        Event.query.filter_by(id=event_id).with_for_update().populate_existing().first()
    )
    if event is None:
        raise NotFound("Event not found")
    return event


def _locked_registration(event_id, student_id):
    return (
        Registration.query.filter_by(event_id=event_id, student_id=student_id)
        .with_for_update()
        .populate_existing()
        .first()
    )


def register(student, event_id):
    event = _lock_event(event_id)
    if event.status != EVENT_SCHEDULED:
        db.session.rollback()
        raise Conflict("This event is not open for registration")
    if event.start_time <= utcnow():
        db.session.rollback()
        raise Conflict("Registration is closed because the event has already started")

    existing = _locked_registration(event.id, student.id)
    if existing is not None and existing.status == REG_REGISTERED:
        db.session.rollback()
        raise Conflict("You are already registered for this event")

    if locked_seat_count(event.id) >= event.capacity:
        db.session.rollback()
        raise Conflict("This event is full")

    if existing is not None:
        existing.status = REG_REGISTERED
        existing.registered_at = utcnow()
        existing.cancelled_at = None
        registration = existing
    else:
        registration = Registration(event_id=event.id, student_id=student.id, status=REG_REGISTERED)
        db.session.add(registration)

    notification_service.notify(
        [student.id], "Registration confirmed", f"You are registered for '{event.title}'.", event.id
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise Conflict("You are already registered for this event")
    return registration.to_dict(include_event=True)


def cancel(student, event_id):
    event = _lock_event(event_id)
    registration = _locked_registration(event.id, student.id)
    if registration is None or registration.status != REG_REGISTERED:
        db.session.rollback()
        raise NotFound("You are not registered for this event")
    if event.start_time <= utcnow():
        db.session.rollback()
        raise ValidationError("You cannot cancel after the event has started")

    registration.status = REG_CANCELLED
    registration.cancelled_at = utcnow()
    notification_service.notify(
        [student.id], "Registration cancelled", f"Your registration for '{event.title}' was cancelled.", event.id
    )
    db.session.commit()
    return registration.to_dict(include_event=True)


def history_for_student(student, status=None):
    query = Registration.query.filter_by(student_id=student.id)
    if status:
        if status not in (REG_REGISTERED, REG_CANCELLED):
            raise ValidationError("Validation failed", {"status": "Must be 'registered' or 'cancelled'"})
        query = query.filter_by(status=status)
    regs = query.order_by(Registration.registered_at.desc()).all()
    return [r.to_dict(include_event=True) for r in regs]


def list_for_event(organizer, event_id):
    event = get_owned_event(organizer, event_id)
    regs = event.registrations.order_by(Registration.registered_at.asc()).all()
    return {
        "event": event.to_dict(),
        "registrations": [r.to_dict(include_student=True) for r in regs],
    }
