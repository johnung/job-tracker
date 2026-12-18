from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser
from app.models import Application, Contact, User
from app.routers.applications import get_owned_application
from app.schemas.application import ContactOut
from app.schemas.contact import ContactCreate, ContactUpdate

router = APIRouter(tags=["contacts"])


def get_owned_contact(db: Session, contact_id: int, user: User) -> Contact:
    contact = db.scalar(
        select(Contact)
        .join(Application)
        .where(Contact.id == contact_id, Application.user_id == user.id)
    )

    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    return contact


@router.post(
    "/applications/{application_id}/contacts",
    response_model=ContactOut,
    status_code=201,
)
def create_contact(
    application_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    body: ContactCreate,
):
    application = get_owned_application(db, application_id=application_id, user=user)
    contact = Contact(**body.model_dump())
    application.contacts.append(contact)
    db.commit()
    return contact


@router.patch("/contacts/{contact_id}", response_model=ContactOut)
def patch_contact(
    contact_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    body: ContactUpdate,
):
    contact = get_owned_contact(db, contact_id=contact_id, user=user)
    updates = body.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(contact, key, value)

    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(
    contact_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
):
    contact = get_owned_contact(db, contact_id=contact_id, user=user)

    db.delete(contact)
    db.commit()
