from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import engine, get_db
from app.main import app
from app.models import Application, Contact, Event, User
from app.models.event import EventKind
from app.security import create_access_token, hash_password


@pytest.fixture
def db_session():
    """A session whose work is rolled back after each test.

    The outer transaction is never committed; commits inside the code under
    test become savepoints (join_transaction_mode="create_savepoint").
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """TestClient whose routes use the rolled-back test session."""
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db_session):
    """Factory: make_user(email=..., password=...) -> persisted User."""

    def _make_user(email="me@example.com", password="correct-password", name=None):
        user = User(email=email, password_hash=hash_password(password), name=name)
        db_session.add(user)
        db_session.commit()
        return user

    return _make_user


@pytest.fixture
def auth_headers():
    """auth_headers(user) -> {"Authorization": "Bearer <token>"} for that user."""

    def _auth_headers(user):
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return _auth_headers


@pytest.fixture
def make_application(db_session):
    """Factory: make_application(user, company=..., **fields) -> persisted Application.

    Inserts the row directly, so it does NOT write the first stage_change event
    the POST route writes. Use the route when a test needs that event.
    """

    def _make_application(user, company="Acme", role="Backend Engineer", **fields):
        application = Application(user_id=user.id, company=company, role=role, **fields)
        db_session.add(application)
        db_session.commit()
        return application

    return _make_application


@pytest.fixture
def make_contact(db_session):
    """Factory: make_contact(application, name=..., **fields) -> persisted Contact."""

    def _make_contact(application, name="Jane Recruiter", **fields):
        contact = Contact(application_id=application.id, name=name, **fields)
        db_session.add(contact)
        db_session.commit()
        return contact

    return _make_contact


@pytest.fixture
def make_event(db_session):
    """Factory: make_event(application, kind=..., occurred_on=..., **fields) -> persisted Event.

    Inserts the row directly. Unlike POST /applications/{id}/events, it allows
    kind=EventKind.STAGE_CHANGE, so tests can set up system-written events.
    """

    def _make_event(
        application,
        kind=EventKind.NOTE,
        occurred_on=date(2026, 12, 1),
        **fields,
    ):
        event = Event(
            application_id=application.id, kind=kind, occurred_on=occurred_on, **fields
        )
        db_session.add(event)
        db_session.commit()
        return event

    return _make_event
