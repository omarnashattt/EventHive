"""Race for the last seat. Only meaningful on MySQL, where SELECT ... FOR UPDATE locks
the event row; SQLite has no row locks, so the test is skipped there."""
import threading

import pytest

from app.extensions import db
from app.models import Registration


def test_concurrent_registrations_respect_capacity(app, api):
    if db.engine.dialect.name != "mysql":
        pytest.skip("row locking is only exercised against MySQL")

    org = api.organizer()
    event = api.create_event(org, capacity=1)
    tokens = [api.student(f"racer{i}@uni.edu") for i in range(6)]
    db.session.remove()  # release this thread's connection before the race starts

    results = []
    barrier = threading.Barrier(len(tokens))

    def attempt(token):
        client = app.test_client()
        barrier.wait()
        res = client.post(f"/api/events/{event['id']}/register", headers={"Authorization": f"Bearer {token}"})
        results.append(res.status_code)

    threads = [threading.Thread(target=attempt, args=(t,)) for t in tokens]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == [201] + [409] * (len(tokens) - 1)
    assert Registration.query.filter_by(event_id=event["id"], status="registered").count() == 1


def test_concurrent_double_tap_creates_one_registration(app, api):
    if db.engine.dialect.name != "mysql":
        pytest.skip("row locking is only exercised against MySQL")

    org = api.organizer()
    event = api.create_event(org, capacity=10)
    token = api.student()
    db.session.remove()

    results = []
    barrier = threading.Barrier(4)

    def attempt():
        client = app.test_client()
        barrier.wait()
        res = client.post(f"/api/events/{event['id']}/register", headers={"Authorization": f"Bearer {token}"})
        results.append(res.status_code)

    threads = [threading.Thread(target=attempt) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == [201, 409, 409, 409]
    assert Registration.query.filter_by(event_id=event["id"]).count() == 1
