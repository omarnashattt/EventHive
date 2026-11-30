from flask import request
from flask_jwt_extended import get_jwt

from ..middleware import current_user
from ..services import auth_service
from ..utils.responses import success


def register():
    data = auth_service.register(request.get_json(silent=True))
    return success(data, "Account created", 201)


def login():
    data = auth_service.login(request.get_json(silent=True))
    return success(data, "Logged in")


def logout():
    auth_service.logout(current_user(), get_jwt())
    return success(None, "Logged out")


def me():
    return success(current_user().to_dict())


def update_me():
    data = auth_service.update_profile(current_user(), request.get_json(silent=True))
    return success(data, "Profile updated")
