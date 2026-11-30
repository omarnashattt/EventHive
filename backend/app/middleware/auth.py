"""Authentication and role-based authorization decorators.

The token carries only the user id. The role is always read from the database,
so the backend never trusts role information supplied by the client.
"""
from functools import wraps

from flask import g
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from ..extensions import db
from ..models import User
from ..utils.responses import error


def current_user() -> User:
    return g.current_user


def _load_user():
    verify_jwt_in_request()  # raises -> 401 via the JWT error loaders
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return None
    return db.session.get(User, user_id)


def login_required(fn):
    return roles_required()(fn)


def roles_required(*roles):
    """Require a valid token; if roles are given, the user must have one of them."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_user()
            if user is None:
                return error("Authentication required", 401)
            if roles and user.role not in roles:
                return error("You do not have permission to perform this action", 403)
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
