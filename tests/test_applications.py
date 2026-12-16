from datetime import UTC, date, datetime

import pytest
from sqlalchemy import select

from app.models import Application, Contact, Event
from app.models.application import ApplicationStage
from app.models.event import EventKind


def test_create_application_returns_created_application(
    client, make_user, auth_headers
):
    user = make_user()
    response = client.post(
        "/applications",
        json={"company": "Acme", "role": "Backend Engineer"},
        headers=auth_headers(user),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["company"] == "Acme"
    assert body["role"] == "Backend Engineer"
    assert body["stage"] == "applied"


def test_create_application_writes_first_event(
    client, make_user, auth_headers, db_session
):
    user = make_user()
    response = client.post(
        "/applications",
        json={
            "company": "Acme",
            "role": "Backend Engineer",
            "applied_on": "2026-10-31",
        },
        headers=auth_headers(user),
    )
    assert response.status_code == 201
    body = response.json()
    events = db_session.scalars(
        select(Event).where(Event.application_id == body["id"])
    ).all()
    assert len(events) == 1
    event = events[0]
    assert event.kind == EventKind.STAGE_CHANGE
    assert event.body == "Created at stage: applied"
    assert event.occurred_on == date(2026, 10, 31)


def test_create_application_without_applied_on_dates_event_today(
    client, make_user, auth_headers, db_session
):
    user = make_user()
    response = client.post(
        "/applications",
        json={
            "company": "Acme",
            "role": "Backend Engineer",
        },
        headers=auth_headers(user),
    )
    assert response.status_code == 201
    body = response.json()
    events = db_session.scalars(
        select(Event).where(Event.application_id == body["id"])
    ).all()
    event = events[0]
    assert event.occurred_on == date.today()


def test_create_application_without_company_returns_422(
    client, make_user, auth_headers
):
    user = make_user()
    response = client.post(
        "/applications", json={"role": "Backend Engineer"}, headers=auth_headers(user)
    )
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert len(errors) == 1
    error = errors[0]
    assert error["loc"] == ["body", "company"]
    assert error["type"] == "missing"


def test_create_application_with_unknown_stage_returns_422(
    client, make_user, auth_headers
):
    user = make_user()
    response = client.post(
        "/applications",
        json={"company": "Acme", "role": "Backend Engineer", "stage": "not_a_stage"},
        headers=auth_headers(user),
    )
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert len(errors) == 1
    error = errors[0]
    assert error["loc"] == ["body", "stage"]
    assert error["type"] == "enum"


def test_create_application_without_token_returns_401(client):
    response = client.post(
        "/applications", json={"company": "Acme", "role": "Backend Engineer"}
    )
    assert response.status_code == 401


def test_list_applications_returns_only_your_own(
    client, make_user, make_application, auth_headers
):
    user = make_user()
    other_user = make_user(email="other@email.com")

    make_application(user, company="me")
    make_application(other_user, company="other")

    response = client.get("/applications", headers=auth_headers(user))
    assert response.status_code == 200
    body = response.json()
    companies = [application["company"] for application in body]
    assert companies == ["me"]


def test_list_applications_orders_newest_first(
    client, make_user, make_application, auth_headers
):
    user = make_user()

    make_application(
        user, company="Newer", created_at=datetime(2026, 11, 13, tzinfo=UTC)
    )
    make_application(
        user, company="Older", created_at=datetime(2026, 11, 11, tzinfo=UTC)
    )

    response = client.get("/applications", headers=auth_headers(user))
    assert response.status_code == 200
    body = response.json()
    companies = [application["company"] for application in body]
    assert companies == ["Newer", "Older"]


def test_list_applications_filters_by_stage(
    client, make_user, make_application, auth_headers
):
    user = make_user()
    make_application(user, company="screen", stage=ApplicationStage.SCREEN)
    make_application(user, company="rejected", stage=ApplicationStage.REJECTED)

    response = client.get(
        "/applications", params={"stage": "screen"}, headers=auth_headers(user)
    )
    assert response.status_code == 200
    body = response.json()
    companies = [application["company"] for application in body]
    assert companies == ["screen"]


def test_get_application_includes_contacts_and_events(
    client, make_user, make_application, auth_headers, db_session
):
    user = make_user()
    application = make_application(user, company="Acme")
    application.contacts.append(Contact(name="Jane Recruiter"))
    application.events.append(Event(kind=EventKind.INTERVIEW))
    db_session.commit()

    response = client.get(f"/applications/{application.id}", headers=auth_headers(user))
    assert response.status_code == 200
    body = response.json()

    events = body["events"]
    assert len(events) == 1
    event = events[0]
    assert event["kind"] == "interview"

    contacts = body["contacts"]
    assert len(contacts) == 1
    contact = contacts[0]
    assert contact["name"] == "Jane Recruiter"


def test_get_application_another_user_returns_404(
    client, make_user, auth_headers, make_application
):
    user = make_user()
    other_user = make_user(email="other@email.com")

    other_app = make_application(other_user, company="other")
    response = client.get(f"/applications/{other_app.id}", headers=auth_headers(user))

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_get_application_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.get("/applications/-1", headers=auth_headers(user))
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_patch_updates_sent_field_and_keeps_others(
    client, make_user, auth_headers, make_application
):
    user = make_user()
    application = make_application(user, company="Acme", role="Software Engineer")
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={"company": "Acme2"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["company"] == "Acme2"
    assert body["role"] == "Software Engineer"


def test_patch_stage_change_creates_event(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    application = make_application(user, company="Acme", stage="applied")
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={"stage": "screen"},
    )
    assert response.status_code == 200
    body = response.json()

    events = db_session.scalars(
        select(Event).where(Event.application_id == body["id"])
    ).all()
    assert len(events) == 1
    event = events[0]
    assert event.kind == EventKind.STAGE_CHANGE
    assert event.body == "applied -> screen"
    assert event.occurred_on == date.today()


def test_patch_same_stage_creates_no_event(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    application = make_application(user, company="Acme", stage="applied")
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={"stage": "applied"},
    )
    assert response.status_code == 200
    body = response.json()

    events = db_session.scalars(
        select(Event).where(Event.application_id == body["id"])
    ).all()
    assert len(events) == 0


@pytest.mark.parametrize("field", ["company", "role", "stage"])
def test_patch_null_required_field_returns_422(
    client, make_user, auth_headers, make_application, field
):
    user = make_user()
    application = make_application(user)
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={field: None},
    )
    assert response.status_code == 422


def test_patch_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.patch(
        "/applications/-1", headers=auth_headers(user), json={"company": "Acme2"}
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_patch_another_user_returns_404_and_keeps_application(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_app = make_application(other_user, company="Other")

    response = client.patch(
        f"/applications/{other_app.id}",
        headers=auth_headers(user),
        json={"company": "Hacked"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"
    db_session.refresh(other_app)
    assert other_app.company == "Other"


def test_patch_without_token_returns_401(client, make_user, make_application):
    application = make_application(make_user())
    response = client.patch(
        f"/applications/{application.id}", json={"company": "Acme2"}
    )
    assert response.status_code == 401


def test_patch_without_stage_creates_no_event(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    application = make_application(user, company="Acme")
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={"company": "Acme2"},
    )
    assert response.status_code == 200
    body = response.json()

    events = db_session.scalars(
        select(Event).where(Event.application_id == body["id"])
    ).all()
    assert len(events) == 0


def test_patch_invalid_stage_returns_422(
    client, make_user, auth_headers, make_application
):
    user = make_user()
    application = make_application(user, company="Acme")
    response = client.patch(
        f"/applications/{application.id}",
        headers=auth_headers(user),
        json={"stage": "banana"},
    )
    assert response.status_code == 422


def test_delete_own_application_returns_204(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    application = make_application(user, company="Acme")
    application_id = application.id
    response = client.delete(
        f"/applications/{application_id}", headers=auth_headers(user)
    )
    assert response.status_code == 204
    assert db_session.get(Application, application_id) is None


def test_delete_application_deletes_contacts_and_events(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    application = make_application(user, company="Acme")
    contact = Contact(name="Jane Recruiter")
    event = Event(kind=EventKind.INTERVIEW)

    application.contacts.append(contact)
    application.events.append(event)
    db_session.commit()

    application_id = application.id
    contact_id = contact.id
    event_id = event.id
    response = client.delete(
        f"/applications/{application_id}", headers=auth_headers(user)
    )
    assert response.status_code == 204
    assert db_session.get(Application, application_id) is None
    assert db_session.get(Contact, contact_id) is None
    assert db_session.get(Event, event_id) is None


def test_delete_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.delete("/applications/-1", headers=auth_headers(user))
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_delete_another_user_returns_404_and_keeps_application(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_app_id = make_application(other_user).id

    response = client.delete(
        f"/applications/{other_app_id}", headers=auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"
    assert db_session.get(Application, other_app_id) is not None


def test_delete_without_token_returns_401_and_keeps_application(
    client, make_user, make_application, db_session
):
    application_id = make_application(make_user()).id
    response = client.delete(f"/applications/{application_id}")
    assert response.status_code == 401
    assert db_session.get(Application, application_id) is not None
