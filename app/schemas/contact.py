from pydantic import BaseModel, Field


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    how_met: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None)


class ContactUpdate(BaseModel):
    # name: optional to send, but can't be null
    name: str = Field(default=None, min_length=1, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    how_met: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None)
