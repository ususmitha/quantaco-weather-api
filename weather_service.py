import requests

from datetime import datetime
from models import Weather


# Open-Meteo Historical Forecast API
WEATHER_API_URL = (
    "https://historical-forecast-api.open-meteo.com/v1/forecast"
)

# Weather variables required by the assessment
HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "apparent_temperature",
    "precipitation_probability",
    "precipitation",
    "rain",
    "showers",
    "snowfall",
    "snow_depth"
]


def fetch_and_save_weather(venue, start_date, end_date, db):

    # Prepare API request parameters
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "UTC"
    }

    # Call Open-Meteo API
    response = requests.get(
        WEATHER_API_URL,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    if data.get("error"):
        raise ValueError(data.get("reason", "Weather API returned an error"))

    hourly_data = data.get("hourly")

    if not hourly_data or "time" not in hourly_data:
        raise ValueError("Hourly weather data is missing from API response")

    times = hourly_data["time"]

    if not times:
        raise ValueError("No weather records returned for the requested dates")

    # Verify all requested variables are present
    for variable in HOURLY_VARIABLES:
        if variable not in hourly_data:
            raise ValueError(f"Missing weather variable: {variable}")

        if len(hourly_data[variable]) != len(times):
            raise ValueError(f"Invalid data length for: {variable}")

    saved_count = 0

    try:
        # Process each hourly weather record
        for index, observation in enumerate(times):

            weather_time = datetime.strptime(
                observation,
                "%Y-%m-%dT%H:%M"
            )

            weather_values = {
                variable: hourly_data[variable][index]
                for variable in HOURLY_VARIABLES
            }

            # Check whether this hourly record already exists
            existing_record = db.query(Weather).filter(
                Weather.venue_id == venue.id,
                Weather.observation_time == weather_time
            ).first()

            if existing_record:
                # Update existing record
                for variable, value in weather_values.items():
                    setattr(existing_record, variable, value)

            else:
                # Insert new record
                new_record = Weather(
                    venue_id=venue.id,
                    observation_time=weather_time,
                    **weather_values
                )

                db.add(new_record)

            saved_count += 1

        # Save all records to database
        db.commit()

    except Exception:
        db.rollback()
        raise

    return saved_count