from flask import request

from ..middleware import current_user
from ..services import club_service, event_service
from ..utils.responses import success


def list_clubs():
    return success(club_service.list_clubs(request.args.get("q")))


def get_club(club_id):
    return success(club_service.get_club(club_id).to_dict())


def club_events(club_id):
    club_service.get_club(club_id)  # 404 if the club does not exist
    args = request.args.to_dict()
    args["club_id"] = str(club_id)
    return success(event_service.list_events(current_user(), args))


def my_club():
    return success(club_service.get_own_club(current_user()).to_dict())


def create_club():
    data = club_service.create_club(current_user(), request.get_json(silent=True))
    return success(data, "Club created", 201)


def update_my_club():
    data = club_service.update_own_club(current_user(), request.get_json(silent=True))
    return success(data, "Club updated")


def my_club_events():
    return success(event_service.list_own_events(current_user()))
