from flask import request

from ..middleware import current_user
from ..services import attendance_service, event_service, registration_service
from ..utils.responses import success


def list_events():
    return success(event_service.list_events(current_user(), request.args))


def get_event(event_id):
    return success(event_service.get_event_for_viewer(event_id, current_user()))


def create_event():
    data = event_service.create_event(current_user(), request.get_json(silent=True))
    return success(data, "Event created", 201)


def update_event(event_id):
    data = event_service.update_event(current_user(), event_id, request.get_json(silent=True))
    return success(data, "Event updated")


def cancel_event(event_id):
    data = event_service.cancel_event(current_user(), event_id)
    return success(data, "Event cancelled")


def register_for_event(event_id):
    data = registration_service.register(current_user(), event_id)
    return success(data, "Registered for event", 201)


def cancel_registration(event_id):
    data = registration_service.cancel(current_user(), event_id)
    return success(data, "Registration cancelled")


def event_registrations(event_id):
    return success(registration_service.list_for_event(current_user(), event_id))


def record_attendance(event_id):
    data = attendance_service.record(current_user(), event_id, request.get_json(silent=True))
    return success(data, "Attendance saved")


def get_attendance(event_id):
    return success(attendance_service.list_for_event(current_user(), event_id))
