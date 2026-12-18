from datetime import date
from secrets import token_urlsafe

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    destination_id: str = Field(
        alias="destinationId",
        min_length=2,
        max_length=80,
    )
    start_date: date = Field(alias="startDate")
    end_date: date = Field(alias="endDate")
    number_of_travelers: int = Field(
        default=1,
        alias="numberOfTravelers",
        ge=1,
        le=20,
    )
    idempotency_key: str = Field(
        default_factory=lambda: token_urlsafe(24),
        alias="idempotencyKey",
        min_length=16,
        max_length=100,
    )
    special_requests: str | None = Field(
        default=None,
        alias="specialRequests",
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_travel_dates(self) -> "BookingCreate":
        if self.start_date < date.today():
            raise ValueError("Start date cannot be in the past.")
        if self.end_date <= self.start_date:
            raise ValueError("End date must be after the start date.")
        return self
