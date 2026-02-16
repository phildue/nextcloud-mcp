from pydantic import BaseModel, Field, model_validator


class CreateEventArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    calendar_name: str = Field(..., description="Display name of the calendar")
    title: str = Field(..., description="Event title")
    start: str = Field(..., description="Start datetime or date (ISO 8601)")
    end: str | None = Field(None, description="End datetime or date (ISO 8601)")
    duration_minutes: int | None = Field(
        None, description="Duration in minutes (timed events)"
    )
    duration_days: int | None = Field(
        None, description="Duration in days (all-day events)"
    )
    timezone: str | None = Field(None, description="IANA timezone name")
    description: str | None = Field(None, description="Event description")
    location: str | None = Field(None, description="Event location")
    attendees: list[str] = Field(default_factory=list, description="Attendee emails")
    all_day: bool = Field(False, description="Treat start/end as all-day dates")

    @model_validator(mode="after")
    def validate_end_or_duration(self) -> "CreateEventArgs":
        if self.end is None and self.duration_minutes is None and self.duration_days is None:
            raise ValueError("Provide either end or duration_minutes/duration_days")

        if self.all_day and self.duration_minutes is not None:
            raise ValueError("duration_minutes is not valid for all-day events")

        if not self.all_day and self.duration_days is not None:
            raise ValueError("duration_days is only valid for all-day events")

        return self


class ListEventsArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    calendar_name: str = Field(..., description="Display name of the calendar")
    start_date: str | None = Field(
        None, description="Filter events from this date (ISO 8601, inclusive)"
    )
    end_date: str | None = Field(
        None, description="Filter events until this date (ISO 8601, inclusive)"
    )
    limit: int = Field(
        100, description="Maximum number of events to return (default 100)"
    )


class DeleteEventArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    calendar_name: str = Field(..., description="Display name of the calendar")
    event_uid: str = Field(..., description="UID of the event to delete")


class DeleteNoteArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    note_id: str = Field(..., description="ID of the note to delete")


class CreateNoteArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    note_title: str = Field(..., description="Title of the note")
    note_content: str = Field(default="", description="Content of the note")
    category: str | None = Field(None, description="Category for organizing the note")


class ListNotesArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    limit: int = Field(
        100, description="Maximum number of notes to return (default 100)"
    )
