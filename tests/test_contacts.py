from sqlalchemy import select

from app.models import Contact


def test_create_contact_returns_created_contact_and_201(
    client, make_user, make_application, auth_headers, db_session
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/contacts",
        json={"name": "Jane Recruiter"},
        headers=auth_headers(user),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Jane Recruiter"

    contact = db_session.get(Contact, body["id"])
    assert contact.application_id == application.id


def test_create_contact_without_name_returns_422(
    client, make_user, make_application, auth_headers
):
    user = make_user()
    application = make_application(user)
    response = client.post(
        f"/applications/{application.id}/contacts",
        json={"title": "Recruiter"},
        headers=auth_headers(user),
    )
    assert response.status_code == 422


def test_create_contact_with_missing_application_returns_404(
    client, make_user, auth_headers
):
    user = make_user()
    response = client.post(
        "/applications/-1/contacts",
        json={"name": "Jane Recruiter"},
        headers=auth_headers(user),
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_create_contact_on_another_users_application_returns_404_and_saves_nothing(
    client, make_user, make_application, auth_headers, db_session
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_app = make_application(other_user)

    response = client.post(
        f"/applications/{other_app.id}/contacts",
        json={"name": "Jane Recruiter"},
        headers=auth_headers(user),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"
    contacts = db_session.scalars(
        select(Contact).where(Contact.application_id == other_app.id)
    ).all()
    assert contacts == []


def test_create_contact_without_token_returns_401(client, make_user, make_application):
    application = make_application(make_user())
    response = client.post(
        f"/applications/{application.id}/contacts", json={"name": "Jane Recruiter"}
    )
    assert response.status_code == 401
