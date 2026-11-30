from sqlalchemy import CheckConstraint

from ..extensions import db
from ._common import iso, utcnow

EVENT_SCHEDULED = "scheduled"
EVENT_CANCELLED = "cancelled"
EVENT_COMPLETED = "completed"
EVENT_STATUSES = (EVENT_SCHEDULED, EVENT_CANCELLED, EVENT_COMPLETED)


class Event(db.Model):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="chk_events_capacity"),
        CheckConstraint("end_time > start_time", name="chk_events_time_order"),
        db.Index("idx_events_club", "club_id"),
        db.Index("idx_events_status_start", "status", "start_time"),
    )

    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(255), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    status = db.Column(
        db.Enum(*EVENT_STATUSES, name="event_status"), nullable=False, default=EVENT_SCHEDULED
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    club = db.relationship("Club", back_populates="events")
    registrations = db.relationship("Registration", back_populates="event", lazy="dynamic")

    def registered_count(self) -> int:
        from .registration import REG_REGISTERED

        return self.registrations.filter_by(status=REG_REGISTERED).count()

    def to_dict(self, *, is_registered=None):
        count = self.registered_count()
        data = {
            "id": self.id,
            "club_id": self.club_id,
            "club_name": self.club.name if self.club else None,
            "title": self.title,
            "description": self.description,
            "location": self.location,
            "start_time": iso(self.start_time),
            "end_time": iso(self.end_time),
            "capacity": self.capacity,
            "registered_count": count,
            "seats_left": max(self.capacity - count, 0),
            "status": self.status,
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if is_registered is not None:
            data["is_registered"] = is_registered
        return data
