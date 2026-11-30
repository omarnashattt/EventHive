from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ._common import iso, utcnow

ROLE_STUDENT = "student"
ROLE_ORGANIZER = "organizer"
ROLES = (ROLE_STUDENT, ROLE_ORGANIZER)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(*ROLES, name="user_role"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    club = db.relationship("Club", back_populates="organizer", uselist=False)

    def set_password(self, raw: str) -> None:
        # Werkzeug uses a salted scrypt hash by default.
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "club_id": self.club.id if self.club else None,
            "created_at": iso(self.created_at),
        }
