from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser
from app.models import Application, Event, User
from app.models.event import EventKind
from app.routers.applications import get_owned_application
from app.schemas.application import EventOut
from app.schemas.event import EventCreate

router = APIRouter(tags=["events"])


def get_owned_event(db: Session, event_id: int, user: User) -> Event:
    event = db.scalar(
        select(Event)
        .join(Application)
        .where(Application.user_id == user.id, Event.id == event_id)
    )
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    return event


@router.post(
    "/applications/{application_id}/events", response_model=EventOut, status_code=201
)
def create_event(
    application_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    body: EventCreate,
):
    application = get_owned_application(db, application_id=application_id, user=user)

    event = Event(**body.model_dump())
    application.events.append(event)
    db.commit()

    return event


@router.delete("/events/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
):
    event = get_owned_event(db, event_id=event_id, user=user)
    if event.kind == EventKind.STAGE_CHANGE:
        raise HTTPException(
            status_code=409, detail="Event kind stage_change can't be deleted"
        )

    db.delete(event)
    db.commit()
