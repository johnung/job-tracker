from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser
from app.models import Contact
from app.routers.applications import get_owned_application
from app.schemas.application import ContactOut
from app.schemas.contact import ContactCreate

router = APIRouter(tags=["contacts"])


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
