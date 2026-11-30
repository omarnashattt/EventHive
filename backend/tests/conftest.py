"""Shared fixtures.

Tests run against in-memory SQLite by default (fast, no setup). In CI they also
run against a real MySQL service by setting TEST_DATABASE_URL.
"""
from datetime import timedelta

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models._common import utcnow

PASSWORD = "password123"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


class Api:
    """Tiny helper around the test client that handles JSON and auth headers."""

    def __init__(self, client):
        self.client = client

    def call(self, method, url, token=None, json=None, **kw):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return self.client.open(url, method=method, json=json, headers=headers, **kw)

    def get(self, url, token=None, **kw):
        return self.call("GET", url, token, **kw)

    def post(self, url, token=None, json=None):
        return self.call("POST", url, token, json)

    def put(self, url, token=None, json=None):
        return self.call("PUT", url, token, json)

    def patch(self, url, token=None, json=None):
        return self.call("PATCH", url, token, json)

    def delete(self, url, token=None):
        return self.call("DELETE", url, token)

    def register(self, email, role="student", name="Test User", club_name=None):
        body = {"full_name": name, "email": email, "password": PASSWORD, "role": role}
        if club_name:
            body["club_name"] = club_name
        res = self.post("/api/auth/register", json=body)
        assert res.status_code == 201, res.get_json()
        return res.get_json()["data"]["token"]

    def student(self, email="student@uni.edu", name="Sam Student"):
        return self.register(email, "student", name)

    def organizer(self, email="org@uni.edu", club="Robotics Club", name="Olive Organizer"):
        return self.register(email, "organizer", name, club_name=club)

    def create_event(self, token, **overrides):
        start = utcnow() + timedelta(days=3)
        body = {
            "title": "Intro to Robotics",
            "description": "Hands-on workshop",
            "location": "Engineering Hall 101",
            "start_time": start.isoformat() + "Z",
            "end_time": (start + timedelta(hours=2)).isoformat() + "Z",
            "capacity": 2,
        }
        body.update(overrides)
        res = self.post("/api/events", token, body)
        assert res.status_code == 201, res.get_json()
        return res.get_json()["data"]


@pytest.fixture
def api(client):
    return Api(client)
