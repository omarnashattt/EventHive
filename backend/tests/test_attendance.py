def _setup(api):
    org = api.organizer()
    event = api.create_event(org, capacity=5)
    students = {}
    for name in ("ann", "ben"):
        token = api.student(f"{name}@uni.edu", name.title())
        api.post(f"/api/events/{event['id']}/register", token)
        students[name] = token
    regs = api.get(f"/api/events/{event['id']}/registrations", org).get_json()["data"]["registrations"]
    ids = {r["student"]["full_name"].lower(): r["student_id"] for r in regs}
    return org, event, students, ids


def test_record_and_read_attendance(api):
    org, event, _, ids = _setup(api)
    res = api.put(f"/api/events/{event['id']}/attendance", org, {"records": [
        {"student_id": ids["ann"], "status": "present"},
        {"student_id": ids["ben"], "status": "absent"},
    ]})
    assert res.status_code == 200
    summary = res.get_json()["data"]["summary"]
    assert summary == {"present": 1, "absent": 1, "registered": 2}

    # Updating an existing record changes it instead of duplicating it.
    api.put(f"/api/events/{event['id']}/attendance", org, {"records": [
        {"student_id": ids["ben"], "status": "present"},
    ]})
    data = api.get(f"/api/events/{event['id']}/attendance", org).get_json()["data"]
    assert len(data["records"]) == 2
    assert data["summary"]["present"] == 2


def test_attendance_only_for_registered_students(api):
    org, event, _, _ = _setup(api)
    api.student("stranger@uni.edu")
    from app.models import User

    stranger = User.query.filter_by(email="stranger@uni.edu").one().id
    res = api.put(f"/api/events/{event['id']}/attendance", org, {"records": [
        {"student_id": stranger, "status": "present"},
    ]})
    assert res.status_code == 422


def test_attendance_validation(api):
    org, event, _, ids = _setup(api)
    res = api.put(f"/api/events/{event['id']}/attendance", org, {"records": [
        {"student_id": ids["ann"], "status": "maybe"},
    ]})
    assert res.status_code == 422
    assert api.put(f"/api/events/{event['id']}/attendance", org, {"records": []}).status_code == 422


def test_students_and_other_organizers_cannot_mark(api):
    org, event, students, ids = _setup(api)
    body = {"records": [{"student_id": ids["ann"], "status": "present"}]}
    assert api.put(f"/api/events/{event['id']}/attendance", students["ann"], body).status_code == 403
    other = api.organizer("chess@uni.edu", "Chess Club")
    assert api.put(f"/api/events/{event['id']}/attendance", other, body).status_code == 403
    assert api.get(f"/api/events/{event['id']}/attendance", other).status_code == 403


def test_student_sees_own_attendance(api):
    org, event, students, ids = _setup(api)
    api.put(f"/api/events/{event['id']}/attendance", org, {"records": [
        {"student_id": ids["ann"], "status": "present"},
    ]})
    mine = api.get("/api/me/attendance", students["ann"]).get_json()["data"]
    assert [a["status"] for a in mine] == ["present"]
    assert api.get("/api/me/attendance", students["ben"]).get_json()["data"] == []
