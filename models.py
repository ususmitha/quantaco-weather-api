from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint
)

from database import Base


# Venue table
class Venue(Base):
    __tablename__ = "venues"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)


# Weather table
class Weather(Base):
    __tablename__ = "weather"

    id = Column(Integer, primary_key=True, index=True)

    venue_id = Column(
        Integer,
        ForeignKey("venues.id"),
        nullable=False
    )

    observation_time = Column(DateTime, nullable=False)

    temperature_2m = Column(Float)
    relative_humidity_2m = Column(Float)
    dew_point_2m = Column(Float)
    apparent_temperature = Column(Float)
    precipitation_probability = Column(Float)
    precipitation = Column(Float)
    rain = Column(Float)
    showers = Column(Float)
    snowfall = Column(Float)
    snow_depth = Column(Float)

    __table_args__ = (
        UniqueConstraint(
            "venue_id",
            "observation_time",
            name="unique_venue_weather_time"
        ),
    )