from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Club
from ..utils.errors import Conflict, NotFound, ValidationError
from ..utils.validators import clean_email, clean_str, like_pattern, require_json


def list_clubs(search=None):
    query = Club.query
    if search:
        query = query.filter(Club.name.ilike(like_pattern(search), escape="\\"))
    return [c.to_dict() for c in query.order_by(Club.name).all()]


def get_club(club_id):
    club = db.session.get(Club, club_id)
    if club is None:
        raise NotFound("Club not found")
    return club


def get_own_club(organizer):
    if organizer.club is None:
        raise NotFound("You have not created a club profile yet")
    return organizer.club


def _apply_fields(club, payload, *, partial):
    if not partial or "name" in payload:
        club.name = clean_str(payload.get("name"), "name", max_len=120, min_len=2)
    if "description" in payload:
        club.description = clean_str(payload.get("description"), "description", required=False, max_len=5000)
    if "contact_email" in payload:
        raw = payload.get("contact_email")
        club.contact_email = clean_email(raw, "contact_email") if raw else None


def create_club(organizer, payload):
    payload = require_json(payload)
    if organizer.club is not None:
        raise Conflict("You already manage a club")
    club = Club(organizer=organizer)
    _apply_fields(club, payload, partial=False)
    return _save(club)


def update_own_club(organizer, payload):
    payload = require_json(payload)
    if not payload:
        raise ValidationError("Nothing to update")
    club = get_own_club(organizer)
    _apply_fields(club, payload, partial=True)
    return _save(club)


def _save(club):
    with db.session.no_autoflush:
        taken = Club.query.filter(Club.name == club.name, Club.id != club.id).first()
    if taken:
        db.session.rollback()
        raise Conflict("A club with this name already exists", {"name": "Name already taken"})
    db.session.add(club)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise Conflict("A club with this name already exists")
    return club.to_dict()
