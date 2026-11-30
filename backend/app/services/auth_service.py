from datetime import datetime, timezone

from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import ROLE_ORGANIZER, ROLES, Club, TokenBlocklist, User
from ..utils.errors import ApiError, Conflict, ValidationError
from ..utils.validators import clean_email, clean_str, require_json

PASSWORD_MIN = 8
PASSWORD_MAX = 128


def _token_for(user: User) -> str:
    return create_access_token(identity=str(user.id))


def _clean_password(value, field="password"):
    if not isinstance(value, str) or not value:
        raise ValidationError("Validation failed", {field: "This field is required"})
    if len(value) < PASSWORD_MIN:
        raise ValidationError("Validation failed", {field: f"Must be at least {PASSWORD_MIN} characters"})
    if len(value) > PASSWORD_MAX:
        raise ValidationError("Validation failed", {field: f"Must be at most {PASSWORD_MAX} characters"})
    return value  # passwords are not trimmed


def register(payload):
    payload = require_json(payload)
    full_name = clean_str(payload.get("full_name"), "full_name", max_len=120, min_len=2)
    email = clean_email(payload.get("email"))
    password = _clean_password(payload.get("password"))
    role = payload.get("role")
    if role not in ROLES:
        raise ValidationError("Validation failed", {"role": "Role must be 'student' or 'organizer'"})

    club_name = None
    if role == ROLE_ORGANIZER:
        club_name = clean_str(payload.get("club_name"), "club_name", required=False, max_len=120, min_len=2)

    if User.query.filter_by(email=email).first():
        raise Conflict("An account with this email already exists", {"email": "Already registered"})
    if club_name and Club.query.filter_by(name=club_name).first():
        raise Conflict("A club with this name already exists", {"club_name": "Name already taken"})

    user = User(full_name=full_name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    if club_name:
        db.session.add(Club(name=club_name, organizer=user, contact_email=email))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise Conflict("An account or club with these details already exists")

    return {"token": _token_for(user), "user": user.to_dict()}


def login(payload):
    payload = require_json(payload)
    email = clean_email(payload.get("email"))
    password = payload.get("password")
    if not isinstance(password, str):
        password = ""
    user = User.query.filter_by(email=email).first()
    # One message for unknown email and wrong password, so emails can't be enumerated.
    if user is None or not user.check_password(password):
        raise ApiError("Invalid email or password", status=401)
    return {"token": _token_for(user), "user": user.to_dict()}


def logout(user, jwt_payload):
    """Revoke the current access token by storing its jti."""
    expires_at = datetime.fromtimestamp(jwt_payload["exp"], tz=timezone.utc).replace(tzinfo=None)
    if not TokenBlocklist.query.filter_by(jti=jwt_payload["jti"]).first():
        db.session.add(TokenBlocklist(jti=jwt_payload["jti"], user_id=user.id, expires_at=expires_at))
        db.session.commit()


def is_token_revoked(jti) -> bool:
    return db.session.query(TokenBlocklist.id).filter_by(jti=jti).first() is not None


def update_profile(user, payload):
    """Update name, email or password. The role can never be changed here."""
    payload = require_json(payload)
    if "role" in payload:
        raise ValidationError("Validation failed", {"role": "Role cannot be changed"})
    changed = False

    if "full_name" in payload:
        user.full_name = clean_str(payload.get("full_name"), "full_name", max_len=120, min_len=2)
        changed = True

    if "email" in payload:
        email = clean_email(payload.get("email"))
        if email != user.email:
            if User.query.filter(User.email == email, User.id != user.id).first():
                raise Conflict("An account with this email already exists", {"email": "Already registered"})
            user.email = email
        changed = True

    if "new_password" in payload:
        if not user.check_password(payload.get("current_password") or ""):
            raise ValidationError("Validation failed", {"current_password": "Current password is incorrect"})
        user.set_password(_clean_password(payload.get("new_password"), "new_password"))
        changed = True

    if not changed:
        raise ValidationError("Nothing to update")
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise Conflict("An account with this email already exists")
    return user.to_dict()
