from datetime import datetime

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Venue(Base):
    __tablename__ = "venues"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    latitude: Mapped[float]
    longitude: Mapped[float]


class Weather(Base):
    __tablename__ = "weather"
    __table_args__ = (
        UniqueConstraint("venue_id", "observation_time", name="unique_venue_weather_time"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"))
    observation_time: Mapped[datetime]
    temperature_2m: Mapped[float | None]
    relative_humidity_2m: Mapped[float | None]
    dew_point_2m: Mapped[float | None]
    apparent_temperature: Mapped[float | None]
    precipitation_probability: Mapped[float | None]
    precipitation: Mapped[float | None]
    rain: Mapped[float | None]
    showers: Mapped[float | None]
    snowfall: Mapped[float | None]
    snow_depth: Mapped[float | None]
