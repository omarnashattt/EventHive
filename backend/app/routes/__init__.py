"""URL map. Each route declares who may call it; controllers do the work.

Access legend:  public | login (any role) | student | organizer
Organizer ownership of a specific event is enforced in event_service.get_owned_event.
"""
from flask import Blueprint

from ..controllers import (
    auth_controller as auth,
    club_controller as clubs,
    event_controller as events,
    student_controller as me,
)
from ..middleware import login_required, roles_required
from ..models import ROLE_ORGANIZER, ROLE_STUDENT

student_only = roles_required(ROLE_STUDENT)
organizer_only = roles_required(ROLE_ORGANIZER)

api = Blueprint("api", __name__, url_prefix="/api")


def route(rule, view, methods, guard=None):
    endpoint = f"{view.__module__.rsplit('.', 1)[-1]}_{view.__name__}"
    api.add_url_rule(rule, endpoint, guard(view) if guard else view, methods=methods)


# --- Auth & profile ---------------------------------------------------------
route("/auth/register", auth.register, ["POST"])
route("/auth/login", auth.login, ["POST"])
route("/auth/logout", auth.logout, ["POST"], login_required)
route("/auth/me", auth.me, ["GET"], login_required)
route("/auth/me", auth.update_me, ["PATCH"], login_required)

# --- Clubs ------------------------------------------------------------------
route("/clubs", clubs.list_clubs, ["GET"], login_required)
route("/clubs", clubs.create_club, ["POST"], organizer_only)
route("/clubs/me", clubs.my_club, ["GET"], organizer_only)
route("/clubs/me", clubs.update_my_club, ["PUT", "PATCH"], organizer_only)
route("/clubs/me/events", clubs.my_club_events, ["GET"], organizer_only)
route("/clubs/<int:club_id>", clubs.get_club, ["GET"], login_required)
route("/clubs/<int:club_id>/events", clubs.club_events, ["GET"], login_required)

# --- Events -----------------------------------------------------------------
route("/events", events.list_events, ["GET"], login_required)
route("/events", events.create_event, ["POST"], organizer_only)
route("/events/<int:event_id>", events.get_event, ["GET"], login_required)
route("/events/<int:event_id>", events.update_event, ["PUT", "PATCH"], organizer_only)
route("/events/<int:event_id>/cancel", events.cancel_event, ["PATCH"], organizer_only)

# --- Registrations ----------------------------------------------------------
route("/events/<int:event_id>/register", events.register_for_event, ["POST"], student_only)
route("/events/<int:event_id>/register", events.cancel_registration, ["DELETE"], student_only)
route("/events/<int:event_id>/registrations", events.event_registrations, ["GET"], organizer_only)
route("/me/registrations", me.my_registrations, ["GET"], student_only)

# --- Attendance -------------------------------------------------------------
route("/events/<int:event_id>/attendance", events.get_attendance, ["GET"], organizer_only)
route("/events/<int:event_id>/attendance", events.record_attendance, ["PUT"], organizer_only)
route("/me/attendance", me.my_attendance, ["GET"], student_only)

# --- Notifications ----------------------------------------------------------
route("/notifications", me.notifications, ["GET"], login_required)
route("/notifications/read-all", me.mark_all_notifications_read, ["PATCH"], login_required)
route("/notifications/<int:notification_id>/read", me.mark_notification_read, ["PATCH"], login_required)


def register_blueprints(app):
    app.register_blueprint(api)
