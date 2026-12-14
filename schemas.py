from pydantic import BaseModel, Field, model_validator
from datetime import date


class WeatherRequest(BaseModel):

    venue_id: int = Field(
        ...,
        gt=0,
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

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date > self.end_date:
            raise ValueError("Start date cannot be after end date")

        return self