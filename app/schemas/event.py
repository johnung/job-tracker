from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.models.event import EventKind


class EventCreate(BaseModel):
    occurred_on: date
    kind: EventKind = EventKind.NOTE
    body: str | None = Field(default=None)

    @field_validator("kind")
    @classmethod
    def kind_restricted(cls, value: EventKind) -> EventKind:
        if value == EventKind.STAGE_CHANGE:
            raise ValueError("stage_change events are created automatically")
        return value
