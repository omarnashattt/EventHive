from ..extensions import db
from ._common import iso, utcnow


class Club(db.Model):
    __tablename__ = "clubs"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text)
    contact_email = db.Column(db.String(255))
    # One organizer manages exactly one club.
    organizer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    organizer = db.relationship("User", back_populates="club")
    events = db.relationship("Event", back_populates="club", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "contact_email": self.contact_email,
            "organizer_id": self.organizer_id,
            "organizer_name": self.organizer.full_name if self.organizer else None,
            "created_at": iso(self.created_at),
        }
