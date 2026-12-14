from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Venue, Weather
from schemas import WeatherRequest
from weather_service import fetch_and_save_weather


app = FastAPI(
    title="Quantaco Weather API",
    description="API for collecting and storing venue weather data",
    version="1.0.0"
)


# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def home():
    return {
        "message": "Welcome to Quantaco Weather API",
        "status": "Running successfully"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Get all registered venues
@app.get("/venues")
def get_venues(db: Session = Depends(get_db)):
    venues = db.query(Venue).order_by(Venue.id).all()

    return [
        {
            "id": venue.id,
            "name": venue.name,
            "latitude": venue.latitude,
            "longitude": venue.longitude
        }
        for venue in venues
    ]


# Fetch and save weather data
@app.post("/weather/fetch")
def fetch_weather(
    request: WeatherRequest,
    db: Session = Depends(get_db)
):
    # Find the requested venue
    venue = db.query(Venue).filter(
        Venue.id == request.venue_id
    ).first()

    if not venue:
        raise HTTPException(
            status_code=404,
            detail="Venue not found"
        )

    try:
        saved_count = fetch_and_save_weather(
            venue,
            request.start_date,
            request.end_date,
            db
        )

        return {
            "status": "success",
            "message": "Weather data fetched and saved successfully",
            "venue_id": venue.id,
            "venue_name": venue.name,
            "start_date": request.start_date,
            "end_date": request.end_date,
            "records_saved": saved_count
        }

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Weather processing or saving failed: {str(error)}"
        )


# Retrieve stored weather records
@app.get("/weather/{venue_id}")
def get_weather(
    venue_id: int,
    db: Session = Depends(get_db)
):
    records = db.query(Weather).filter(
        Weather.venue_id == venue_id
    ).order_by(Weather.observation_time).all()

    return {
        "venue_id": venue_id,
        "records_count": len(records),
        "weather_records": [
            {
                "observation_time": record.observation_time,
                "temperature_2m": record.temperature_2m,
                "relative_humidity_2m": record.relative_humidity_2m,
                "dew_point_2m": record.dew_point_2m,
                "apparent_temperature": record.apparent_temperature,
                "precipitation_probability": record.precipitation_probability,
                "precipitation": record.precipitation,
                "rain": record.rain,
                "showers": record.showers,
                "snowfall": record.snowfall,
                "snow_depth": record.snow_depth
            }
            for record in records
        ]
    }