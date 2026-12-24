from sqlalchemy import select

from app.models import Event
from app.models.event import EventKind


def test_create_event_returns_created_event_and_201(
    client, auth_headers, make_user, make_application, db_session
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/events",
        json={"occurred_on": "2026-12-25"},
        headers=auth_headers(user),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["occurred_on"] == "2026-12-25"
    assert body["kind"] == "note"

    event = db_session.get(Event, body["id"])
    assert event.application_id == application.id


def test_create_event_on_another_users_application_returns_404_and_saves_nothing(
    client, make_user, make_application, auth_headers, db_session
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_application = make_application(other_user)
    response = client.post(
        f"/applications/{other_application.id}/events",
        json={"occurred_on": "2026-12-25"},
        headers=auth_headers(user),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"

    events = db_session.scalars(
        select(Event).where(Event.application_id == other_application.id)
    ).all()
    assert len(events) == 0


def test_create_event_with_missing_application_returns_404(
    client, make_user, auth_headers
):
    user = make_user()
    response = client.post(
        "/applications/-1/events",
        json={"occurred_on": "2026-12-25"},
        headers=auth_headers(user),
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_create_event_without_token_returns_401_and_saves_nothing(
    client, make_user, make_application, db_session
):
    application = make_application(make_user())
    response = client.post(
        f"/applications/{application.id}/events", json={"occurred_on": "2026-12-25"}
    )
    assert response.status_code == 401

    events = db_session.scalars(
        select(Event).where(Event.application_id == application.id)
    ).all()
    assert len(events) == 0


def test_create_event_with_null_kind_returns_422(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/events",
        json={"occurred_on": "2026-12-25", "kind": None},
        headers=auth_headers(user),
    )
    assert response.status_code == 422


def test_create_stage_change_event_returns_422_and_saves_nothing(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/events",
        json={"kind": "stage_change", "occurred_on": "2026-12-25"},
        headers=auth_headers(user),
    )
    assert response.status_code == 422
    assert (
        "stage_change events are created automatically"
        in response.json()["detail"][0]["msg"]
    )

    events = db_session.scalars(
        select(Event).where(Event.application_id == application.id)
    ).all()
    assert len(events) == 0


def test_create_event_without_occurred_on_returns_422(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/events",
        json={},
        headers=auth_headers(user),
    )
    assert response.status_code == 422


def test_delete_stage_change_event_returns_409_and_keeps_event(
    client, make_user, make_application, make_event, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    event = make_event(application, kind=EventKind.STAGE_CHANGE)

    response = client.delete(f"/events/{event.id}", headers=auth_headers(user))
    assert response.status_code == 409
    assert response.json()["detail"] == "Event kind stage_change can't be deleted"
    assert db_session.get(Event, event.id) is not None


def test_delete_event_returns_204(
    client, make_user, make_application, make_event, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    event_id = make_event(application).id

    response = client.delete(f"/events/{event_id}", headers=auth_headers(user))
    assert response.status_code == 204
    assert db_session.get(Event, event_id) is None


def test_delete_other_users_event_returns_404_and_keeps_event(
    client, make_user, make_application, make_event, db_session, auth_headers
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_application = make_application(other_user)
    event_id = make_event(other_application).id

    response = client.delete(f"/events/{event_id}", headers=auth_headers(user))
    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"
    assert db_session.get(Event, event_id) is not None


def test_delete_event_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.delete("/events/-1", headers=auth_headers(user))
    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_delete_event_without_token_returns_401_and_keeps_event(
    client, make_user, make_application, make_event, db_session
):
    event_id = make_event(make_application(make_user())).id

    response = client.delete(f"/events/{event_id}")
    assert response.status_code == 401
    assert db_session.get(Event, event_id) is not None
