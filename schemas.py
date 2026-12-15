import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class WeatherRequest(BaseModel):

    venue_id: int = Field(
        ...,
        strict=True,
        gt=0,
        le=2_147_483_647,
        description="Unique ID of the venue"
    )

    start_date: date = Field(
        ...,
        description="Start date in YYYY-MM-DD format"
    )

    end_date: date = Field(
        ...,
        description="End date in YYYY-MM-DD format"
    )

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def require_date_string(cls, value: object) -> object:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Use a date in YYYY-MM-DD format")
        return value

    @model_validator(mode="after")
    def validate_dates(self) -> "WeatherRequest":
        if self.start_date > self.end_date:
            raise ValueError("Start date cannot be after end date")

        return self


class WeatherSaved(BaseModel):
    status: Literal["success"]
    message: str
    venue_id: int
    venue_name: str
    start_date: date
    end_date: date
    records_saved: int