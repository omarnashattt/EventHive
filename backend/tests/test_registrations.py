from app.extensions import db
from app.models import Registration


def test_student_registers(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    res = api.post(f"/api/events/{event['id']}/register", student)
    assert res.status_code == 201
    assert res.get_json()["data"]["status"] == "registered"

    detail = api.get(f"/api/events/{event['id']}", student).get_json()["data"]
    assert detail["is_registered"] is True
    assert detail["registered_count"] == 1
    assert detail["seats_left"] == 1


def test_duplicate_registration_prevented(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    assert api.post(f"/api/events/{event['id']}/register", student).status_code == 201
    res = api.post(f"/api/events/{event['id']}/register", student)
    assert res.status_code == 409
    assert "already registered" in res.get_json()["message"]
    assert Registration.query.filter_by(event_id=event["id"]).count() == 1


def test_duplicate_blocked_by_database_constraint(app, api):
    """Even if the service check were bypassed, the UNIQUE constraint rejects a second row."""
    import pytest
    from sqlalchemy.exc import IntegrityError

    from app.models import User

    org = api.organizer()
    event = api.create_event(org)
    api.student()
    sid = User.query.filter_by(email="student@uni.edu").one().id
    db.session.add(Registration(event_id=event["id"], student_id=sid))
    db.session.commit()
    db.session.add(Registration(event_id=event["id"], student_id=sid))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_capacity_enforced(api):
    org = api.organizer()
    event = api.create_event(org, capacity=2)
    for i in range(2):
        assert api.post(f"/api/events/{event['id']}/register", api.student(f"s{i}@uni.edu")).status_code == 201
    res = api.post(f"/api/events/{event['id']}/register", api.student("third@uni.edu"))
    assert res.status_code == 409
    assert res.get_json()["message"] == "This event is full"


def test_cancel_and_reregister(api):
    org = api.organizer()
    event = api.create_event(org, capacity=1)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)

    res = api.delete(f"/api/events/{event['id']}/register", student)
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "cancelled"

    # The freed seat can be taken by someone else.
    other = api.student("other@uni.edu")
    assert api.post(f"/api/events/{event['id']}/register", other).status_code == 201
    # ...and now the original student finds it full.
    assert api.post(f"/api/events/{event['id']}/register", student).status_code == 409


def test_reregister_reuses_row(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)
    api.delete(f"/api/events/{event['id']}/register", student)
    assert api.post(f"/api/events/{event['id']}/register", student).status_code == 201
    assert Registration.query.filter_by(event_id=event["id"]).count() == 1


def test_cancel_without_registration(api):
    org = api.organizer()
    event = api.create_event(org)
    assert api.delete(f"/api/events/{event['id']}/register", api.student()).status_code == 404


def test_organizer_cannot_register(api):
    org = api.organizer()
    event = api.create_event(org)
    assert api.post(f"/api/events/{event['id']}/register", org).status_code == 403


def test_registration_history(api):
    org = api.organizer()
    e1 = api.create_event(org, title="First")
    e2 = api.create_event(org, title="Second")
    student = api.student()
    api.post(f"/api/events/{e1['id']}/register", student)
    api.post(f"/api/events/{e2['id']}/register", student)
    api.delete(f"/api/events/{e2['id']}/register", student)

    history = api.get("/api/me/registrations", student).get_json()["data"]
    assert {h["event"]["title"]: h["status"] for h in history} == {"First": "registered", "Second": "cancelled"}
    active = api.get("/api/me/registrations?status=registered", student).get_json()["data"]
    assert [h["event"]["title"] for h in active] == ["First"]
    assert api.get("/api/me/registrations", org).status_code == 403


def test_organizer_sees_registrations(api):
    org = api.organizer()
    event = api.create_event(org)
    api.post(f"/api/events/{event['id']}/register", api.student("a@uni.edu", "Ann"))
    res = api.get(f"/api/events/{event['id']}/registrations", org)
    assert res.status_code == 200
    regs = res.get_json()["data"]["registrations"]
    assert regs[0]["student"]["full_name"] == "Ann"


def test_registration_notification(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)
    data = api.get("/api/notifications", student).get_json()["data"]
    assert data["unread_count"] == 1
    note = data["items"][0]
    assert note["title"] == "Registration confirmed"

    assert api.patch(f"/api/notifications/{note['id']}/read", student).status_code == 200
    assert api.get("/api/notifications", student).get_json()["data"]["unread_count"] == 0


def test_cannot_read_others_notifications(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)
    note_id = api.get("/api/notifications", student).get_json()["data"]["items"][0]["id"]
    other = api.student("nosy@uni.edu")
    assert api.patch(f"/api/notifications/{note_id}/read", other).status_code == 404


def test_mark_all_read(api):
    org = api.organizer()
    student = api.student()
    for title in ("One", "Two"):
        event = api.create_event(org, title=title)
        api.post(f"/api/events/{event['id']}/register", student)
    res = api.patch("/api/notifications/read-all", student)
    assert res.get_json()["data"]["updated"] == 2
