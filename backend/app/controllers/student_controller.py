from flask import request

from ..middleware import current_user
from ..services import attendance_service, notification_service, registration_service
from ..utils.responses import success


def my_registrations():
    return success(registration_service.history_for_student(current_user(), request.args.get("status")))


def my_attendance():
    return success(attendance_service.history_for_student(current_user()))


def notifications():
    unread_only = (request.args.get("unread") or "").lower() in ("1", "true", "yes")
    return success(notification_service.list_for_user(current_user(), unread_only))


def mark_notification_read(notification_id):
    return success(notification_service.mark_read(current_user(), notification_id), "Marked as read")


def mark_all_notifications_read():
    return success(notification_service.mark_all_read(current_user()), "All notifications marked as read")
