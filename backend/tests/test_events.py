from datetime import timedelta

from app.models._common import utcnow


def test_organizer_creates_event(api):
    org = api.organizer()
    event = api.create_event(org)
    assert event["club_name"] == "Robotics Club"
    assert event["status"] == "scheduled"
    assert event["seats_left"] == 2


def test_student_cannot_create_event(api):
    student = api.student()
    res = api.post("/api/events", student, {"title": "Hack"})
    assert res.status_code == 403


def test_event_validation(api):
    org = api.organizer()
    start = utcnow() + timedelta(days=1)
    res = api.post("/api/events", org, {
        "title": "Bad times",
        "location": "Room 1",
        "start_time": start.isoformat(),
        "end_time": (start - timedelta(hours=1)).isoformat(),
        "capacity": 0,
    })
    assert res.status_code == 422


def test_event_in_past_rejected(api):
    org = api.organizer()
    start = utcnow() - timedelta(days=1)
    res = api.post("/api/events", org, {
        "title": "Yesterday", "location": "Room 1",
        "start_time": start.isoformat(), "end_time": (start + timedelta(hours=1)).isoformat(),
        "capacity": 10,
    })
    assert res.status_code == 422


def test_students_see_events(api):
    org = api.organizer()
    api.create_event(org, title="Robot Wars")
    student = api.student()
    res = api.get("/api/events", student)
    assert res.status_code == 200
    events = res.get_json()["data"]
    assert [e["title"] for e in events] == ["Robot Wars"]
    assert events[0]["is_registered"] is False


def test_search_and_filter(api):
    org = api.organizer()
    api.create_event(org, title="Arduino Basics", location="Lab A")
    api.create_event(org, title="Drone Racing", location="Field")
    other = api.organizer("chess@uni.edu", "Chess Club")
    api.create_event(other, title="Blitz Tournament", location="Lab A")
    student = api.student()

    titles = lambda res: sorted(e["title"] for e in res.get_json()["data"])  # noqa: E731
    assert titles(api.get("/api/events?q=drone", student)) == ["Drone Racing"]
    assert titles(api.get("/api/events?q=Lab A", student)) == ["Arduino Basics", "Blitz Tournament"]
    chess_id = api.get("/api/clubs/me", other).get_json()["data"]["id"]
    assert titles(api.get(f"/api/events?club_id={chess_id}", student)) == ["Blitz Tournament"]
    assert titles(api.get("/api/events?q=100%", student)) == []


def test_available_filter_hides_full_events(api):
    org = api.organizer()
    full = api.create_event(org, title="Tiny", capacity=1)
    api.create_event(org, title="Roomy", capacity=10)
    api.post(f"/api/events/{full['id']}/register", api.student("first@uni.edu"))
    student = api.student()
    res = api.get("/api/events?available=true", student)
    assert [e["title"] for e in res.get_json()["data"]] == ["Roomy"]


def test_update_own_event_and_notify(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)

    res = api.put(f"/api/events/{event['id']}", org, {"location": "Main Auditorium", "capacity": 50})
    assert res.status_code == 200
    assert res.get_json()["data"]["location"] == "Main Auditorium"

    notes = api.get("/api/notifications", student).get_json()["data"]["items"]
    assert any(n["title"] == "Event updated" for n in notes)


def test_organizer_cannot_edit_other_clubs_event(api):
    owner = api.organizer()
    event = api.create_event(owner)
    intruder = api.organizer("chess@uni.edu", "Chess Club")
    assert api.put(f"/api/events/{event['id']}", intruder, {"title": "Hijacked"}).status_code == 403
    assert api.patch(f"/api/events/{event['id']}/cancel", intruder).status_code == 403
    assert api.get(f"/api/events/{event['id']}/registrations", intruder).status_code == 403


def test_capacity_cannot_drop_below_registrations(api):
    org = api.organizer()
    event = api.create_event(org, capacity=2)
    for i in range(2):
        api.post(f"/api/events/{event['id']}/register", api.student(f"s{i}@uni.edu"))
    res = api.put(f"/api/events/{event['id']}", org, {"capacity": 1})
    assert res.status_code == 422


def test_cancel_event(api):
    org = api.organizer()
    event = api.create_event(org)
    student = api.student()
    api.post(f"/api/events/{event['id']}/register", student)

    res = api.patch(f"/api/events/{event['id']}/cancel", org)
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "cancelled"
    assert api.patch(f"/api/events/{event['id']}/cancel", org).status_code == 409

    # Cancelled events disappear from the default list and can't be joined.
    assert api.get("/api/events", student).get_json()["data"] == []
    assert api.post(f"/api/events/{event['id']}/register", api.student("late@uni.edu")).status_code == 409
    notes = api.get("/api/notifications", student).get_json()["data"]["items"]
    assert notes[0]["title"] == "Event cancelled"


def test_my_club_events_lists_all_statuses(api):
    org = api.organizer()
    a = api.create_event(org, title="Keep me")
    b = api.create_event(org, title="Cancel me")
    api.patch(f"/api/events/{b['id']}/cancel", org)
    res = api.get("/api/clubs/me/events", org)
    statuses = {e["title"]: e["status"] for e in res.get_json()["data"]}
    assert statuses == {"Keep me": "scheduled", "Cancel me": "cancelled"}
    assert a["id"] != b["id"]


def test_club_profile_update(api):
    org = api.organizer()
    res = api.patch("/api/clubs/me", org, {"description": "We build robots", "contact_email": "bots@uni.edu"})
    assert res.status_code == 200
    assert res.get_json()["data"]["description"] == "We build robots"
    student = api.student()
    assert api.patch("/api/clubs/me", student, {"description": "x"}).status_code == 403


def test_club_name_unique(api):
    api.organizer()
    second = api.organizer("other@uni.edu", "Chess Club")
    assert api.patch("/api/clubs/me", second, {"name": "Robotics Club"}).status_code == 409


def test_unknown_event_404(api):
    student = api.student()
    assert api.get("/api/events/999", student).status_code == 404
