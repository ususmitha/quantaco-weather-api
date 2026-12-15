import logging
from collections.abc import Iterator

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Venue, Weather
from schemas import WeatherRequest, WeatherSaved
from weather_service import (
    HOURLY_VARIABLES,
    WeatherProviderError,
    WeatherProviderTimeout,
    fetch_and_save_weather,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Quantaco Weather API",
    description="API for collecting and storing venue weather data",
    version="1.0.0"
)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


@app.exception_handler(SQLAlchemyError)
def handle_database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
    logger.error("Database operation failed for %s (%s)", request.url.path, type(error).__name__)
    return JSONResponse(status_code=503, content={"detail": "Database operation failed"})


@app.get("/")
def home():
    return {
        "message": "Welcome to Quantaco Weather API",
        "status": "Running successfully"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/venues")
def get_venues(db: Session = Depends(get_db)):
    venues = db.scalars(select(Venue).order_by(Venue.id))

    return [
        {
            "id": venue.id,
            "name": venue.name,
            "latitude": venue.latitude,
            "longitude": venue.longitude
        }
        for venue in venues
    ]


@app.post("/weather/fetch", response_model=WeatherSaved)
def fetch_weather(
    request: WeatherRequest,
    db: Session = Depends(get_db)
) -> WeatherSaved:
    with db.begin():
        venue = db.get(Venue, request.venue_id)
        if venue is None:
            raise HTTPException(status_code=404, detail="Venue not found")
        venue_name = venue.name

    try:
        saved_count = fetch_and_save_weather(venue, request.start_date, request.end_date, db)
    except WeatherProviderTimeout as error:
        logger.warning("Weather request timed out for venue %s", request.venue_id)
        raise HTTPException(504, "Weather provider timed out; no weather data saved") from error
    except WeatherProviderError as error:
        logger.warning("Weather provider failed for venue %s: %s", request.venue_id, error)
        raise HTTPException(502, "Weather provider failed or returned invalid data; no weather data saved") from error

    return WeatherSaved(
        status="success",
        message="Weather data fetched and saved successfully",
        venue_id=request.venue_id,
        venue_name=venue_name,
        start_date=request.start_date,
        end_date=request.end_date,
        records_saved=saved_count,
    )


@app.get("/weather/{venue_id}")
def get_weather(
    venue_id: int,
    db: Session = Depends(get_db)
):
    records = db.scalars(
        select(Weather)
        .where(Weather.venue_id == venue_id)
        .order_by(Weather.observation_time)
    ).all()

    return {
        "venue_id": venue_id,
        "records_count": len(records),
        "weather_records": [
            {
                "observation_time": record.observation_time,
                **{variable: getattr(record, variable) for variable in HOURLY_VARIABLES},
            }
            for record in records
        ]
    }