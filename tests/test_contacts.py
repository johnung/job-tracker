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


def test_patch_contact_updates_sent_field_and_keeps_others(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    contact = Contact(name="Jane Recruiter", title="Recruiter")
    application.contacts.append(contact)
    db_session.commit()

    response = client.patch(
        f"/contacts/{contact.id}",
        json={"title": "Lead Recruiter"},
        headers=auth_headers(user),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Lead Recruiter"
    assert body["name"] == "Jane Recruiter"


def test_patch_another_user_returns_404_and_keeps_contact(
    client, make_user, auth_headers, make_application, db_session
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_application = make_application(other_user)
    other_contact = Contact(name="Jane Recruiter", title="Other Recruiter")
    other_application.contacts.append(other_contact)
    db_session.commit()
    response = client.patch(
        f"/contacts/{other_contact.id}",
        json={"title": "Recruiter"},
        headers=auth_headers(user),
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Contact not found"

    db_session.refresh(other_contact)
    assert other_contact.title == "Other Recruiter"


def test_patch_null_required_name_returns_422(
    client, make_user, make_application, auth_headers, db_session
):
    user = make_user()
    application = make_application(user)
    contact = Contact(name="Jane Recruiter")
    application.contacts.append(contact)
    db_session.commit()
    response = client.patch(
        f"/contacts/{contact.id}", headers=auth_headers(user), json={"name": None}
    )
    assert response.status_code == 422


def test_patch_contact_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.patch(
        "/contacts/-1", json={"title": "Recruiter"}, headers=auth_headers(user)
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Contact not found"


def test_patch_contact_without_token_returns_401(
    client, make_user, make_application, db_session
):
    application = make_application(make_user())
    contact = Contact(name="Jane Recruiter")
    application.contacts.append(contact)
    db_session.commit()
    response = client.patch(f"/contacts/{contact.id}", json={"title": "Recruiter"})
    assert response.status_code == 401


def test_delete_contact_returns_204(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    application = make_application(user)
    contact = Contact(name="Jane Recruiter")
    application.contacts.append(contact)
    db_session.commit()
    contact_id = contact.id

    response = client.delete(f"/contacts/{contact_id}", headers=auth_headers(user))

    assert response.status_code == 204
    assert db_session.get(Contact, contact_id) is None


def test_delete_other_user_contact_returns_404_and_keeps_contact(
    client, make_user, make_application, db_session, auth_headers
):
    user = make_user()
    other_user = make_user(email="other@email.com")
    other_contact = Contact(name="Jane Recruiter")
    other_application = make_application(other_user)
    other_application.contacts.append(other_contact)
    db_session.commit()
    other_contact_id = other_contact.id

    response = client.delete(
        f"/contacts/{other_contact_id}", headers=auth_headers(user)
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Contact not found"
    assert db_session.get(Contact, other_contact_id) is not None


def test_delete_contact_with_missing_id_returns_404(client, make_user, auth_headers):
    user = make_user()
    response = client.delete("/contacts/-1", headers=auth_headers(user))
    assert response.status_code == 404
    assert response.json()["detail"] == "Contact not found"


def test_delete_contact_without_token_returns_401_and_keeps_contact(
    client, make_user, make_application, db_session
):
    application = make_application(make_user())
    contact = Contact(name="Jane Recruiter")
    application.contacts.append(contact)
    db_session.commit()
    contact_id = contact.id

    response = client.delete(f"/contacts/{contact_id}")

    assert response.status_code == 401
    assert db_session.get(Contact, contact_id) is not None
