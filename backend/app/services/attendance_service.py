from ..extensions import db
from ..models import (
    ATTENDANCE_ABSENT, ATTENDANCE_PRESENT, EVENT_CANCELLED, REG_REGISTERED, Attendance, Registration,
)
from ..utils.errors import Conflict, ValidationError
from ..utils.validators import require_json
from .event_service import get_owned_event

VALID = (ATTENDANCE_PRESENT, ATTENDANCE_ABSENT)


def record(organizer, event_id, payload):
    """Create or update attendance for registered students.

    Body: {"records": [{"student_id": 1, "status": "present"}, ...]}
    Only the organizer who owns the event can do this (checked by get_owned_event),
    and only students with an active registration can be marked.
    """
    payload = require_json(payload)
    event = get_owned_event(organizer, event_id)
    if event.status == EVENT_CANCELLED:
        raise Conflict("Attendance cannot be recorded for a cancelled event")

    records = payload.get("records")
    if not isinstance(records, list) or not records:
        raise ValidationError("Validation failed", {"records": "Provide a non-empty list of records"})

    registered = {
        r.student_id
        for r in Registration.query.filter_by(event_id=event.id, status=REG_REGISTERED).all()
    }
    errors = {}
    cleaned = {}
    for i, item in enumerate(records):
        if not isinstance(item, dict):
            errors[f"records[{i}]"] = "Must be an object"
            continue
        sid, status = item.get("student_id"), item.get("status")
        if isinstance(sid, bool) or not isinstance(sid, int):
            errors[f"records[{i}].student_id"] = "Must be an integer"
        elif sid not in registered:
            errors[f"records[{i}].student_id"] = "Student is not registered for this event"
        if status not in VALID:
            errors[f"records[{i}].status"] = "Must be 'present' or 'absent'"
        if f"records[{i}].student_id" not in errors and f"records[{i}].status" not in errors:
            cleaned[sid] = status
    if errors:
        raise ValidationError("Validation failed", errors)

    existing = {
        a.student_id: a
        for a in Attendance.query.filter(
            Attendance.event_id == event.id, Attendance.student_id.in_(cleaned.keys())
        ).all()
    }
    for sid, status in cleaned.items():
        row = existing.get(sid)
        if row is None:
            db.session.add(Attendance(event_id=event.id, student_id=sid, status=status, marked_by=organizer.id))
        else:
            row.status = status
            row.marked_by = organizer.id
    db.session.commit()
    return list_for_event(organizer, event_id)


def list_for_event(organizer, event_id):
    event = get_owned_event(organizer, event_id)
    rows = Attendance.query.filter_by(event_id=event.id).all()
    present = sum(1 for r in rows if r.status == ATTENDANCE_PRESENT)
    return {
        "event_id": event.id,
        "records": [r.to_dict() for r in rows],
        "summary": {"present": present, "absent": len(rows) - present, "registered": event.registered_count()},
    }


def history_for_student(student):
    rows = Attendance.query.filter_by(student_id=student.id).all()
    return [r.to_dict() for r in rows]
