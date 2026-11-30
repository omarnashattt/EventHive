from tests.conftest import PASSWORD


def test_health(api):
    res = api.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["data"]["database"] == "ok"


def test_student_register_and_login(api):
    api.student("alice@uni.edu", "Alice")
    res = api.post("/api/auth/login", json={"email": "ALICE@uni.edu", "password": PASSWORD})
    body = res.get_json()
    assert res.status_code == 200
    assert body["success"] is True
    assert body["data"]["user"]["role"] == "student"
    assert body["data"]["token"]


def test_password_is_hashed(app, api):
    from app.models import User

    api.student("hash@uni.edu")
    user = User.query.filter_by(email="hash@uni.edu").one()
    assert user.password_hash != PASSWORD
    assert user.check_password(PASSWORD)


def test_organizer_register_creates_club(api):
    token = api.organizer()
    res = api.get("/api/clubs/me", token)
    assert res.status_code == 200
    assert res.get_json()["data"]["name"] == "Robotics Club"


def test_duplicate_email_rejected(api):
    api.student("dup@uni.edu")
    res = api.post("/api/auth/register", json={
        "full_name": "Again", "email": "dup@uni.edu", "password": PASSWORD, "role": "student",
    })
    assert res.status_code == 409


def test_register_validation(api):
    res = api.post("/api/auth/register", json={
        "full_name": "X", "email": "not-an-email", "password": "short", "role": "admin",
    })
    assert res.status_code == 422
    assert res.get_json()["success"] is False


def test_only_two_roles_allowed(api):
    res = api.post("/api/auth/register", json={
        "full_name": "Eve Admin", "email": "eve@uni.edu", "password": PASSWORD, "role": "admin",
    })
    assert res.status_code == 422
    assert "role" in res.get_json()["errors"]


def test_wrong_password(api):
    api.student("bob@uni.edu")
    res = api.post("/api/auth/login", json={"email": "bob@uni.edu", "password": "wrong-password"})
    assert res.status_code == 401


def test_me_requires_token(api):
    assert api.get("/api/auth/me").status_code == 401
    assert api.get("/api/auth/me", "garbage.token.value").status_code == 401


def test_logout_revokes_token(api):
    token = api.student()
    assert api.get("/api/auth/me", token).status_code == 200
    assert api.post("/api/auth/logout", token).status_code == 200
    res = api.get("/api/auth/me", token)
    assert res.status_code == 401


def test_update_profile(api):
    token = api.student()
    res = api.patch("/api/auth/me", token, {"full_name": "Samantha Student"})
    assert res.status_code == 200
    assert res.get_json()["data"]["full_name"] == "Samantha Student"


def test_change_password_requires_current(api):
    token = api.student("pw@uni.edu")
    bad = api.patch("/api/auth/me", token, {"current_password": "nope", "new_password": "newpassword1"})
    assert bad.status_code == 422
    ok = api.patch("/api/auth/me", token, {"current_password": PASSWORD, "new_password": "newpassword1"})
    assert ok.status_code == 200
    login = api.post("/api/auth/login", json={"email": "pw@uni.edu", "password": "newpassword1"})
    assert login.status_code == 200


def test_role_cannot_be_changed_via_profile(api):
    token = api.student()
    res = api.patch("/api/auth/me", token, {"role": "organizer"})
    assert res.status_code == 422
    assert api.get("/api/auth/me", token).get_json()["data"]["role"] == "student"
