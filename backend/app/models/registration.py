from ..extensions import db
from ._common import iso, utcnow

REG_REGISTERED = "registered"
REG_CANCELLED = "cancelled"
REG_STATUSES = (REG_REGISTERED, REG_CANCELLED)


class Registration(db.Model):
    """A student's registration for an event.

    (event_id, student_id) is unique, so each student has at most one row per event.
    Cancelling flips the status instead of deleting the row, and registering again
    reuses it. That makes duplicate registrations impossible at the database level.
    """

    __tablename__ = "event_registrations"
    __table_args__ = (
        db.UniqueConstraint("event_id", "student_id", name="uq_event_registrations_event_student"),
        db.Index("idx_event_registrations_student", "student_id"),
        db.Index("idx_event_registrations_event_status", "event_id", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = db.Column(
        db.Enum(*REG_STATUSES, name="registration_status"), nullable=False, default=REG_REGISTERED
    )
    registered_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    cancelled_at = db.Column(db.DateTime)

    event = db.relationship("Event", back_populates="registrations")
    student = db.relationship("User")

    def to_dict(self, *, include_event=False, include_student=False):
        data = {
            "id": self.id,
            "event_id": self.event_id,
            "student_id": self.student_id,
            "status": self.status,
            "registered_at": iso(self.registered_at),
            "cancelled_at": iso(self.cancelled_at),
        }
        if include_event:
            data["event"] = self.event.to_dict()
        if include_student:
            data["student"] = {
                "id": self.student.id,
                "full_name": self.student.full_name,
                "email": self.student.email,
            }
        return data
