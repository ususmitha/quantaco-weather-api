import logging
import sys
from datetime import date, datetime, time, timedelta

import requests
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from models import Venue, Weather

logger = logging.getLogger(__name__)
WEATHER_API_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
HOURLY_VARIABLES = (
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "apparent_temperature",
    "precipitation_probability",
    "precipitation",
    "rain",
    "showers",
    "snowfall",
    "snow_depth",
)
PERCENTAGES = {"relative_humidity_2m", "precipitation_probability"}
NONNEGATIVE = {"precipitation", "rain", "showers", "snowfall", "snow_depth"}
HOUR = timedelta(hours=1)


class WeatherProviderError(Exception):
    pass


class WeatherProviderTimeout(WeatherProviderError):
    pass


def _validate_measurements(variable: str, values: object, count: int) -> list[float | None]:
    if not isinstance(values, list) or len(values) != count:
        raise WeatherProviderError(f"Missing or misaligned series: {variable}")

    for value in values:
        if value is None:
            continue
        if type(value) not in (int, float) or not -sys.float_info.max <= value <= sys.float_info.max:
            raise WeatherProviderError(f"Invalid numeric measurement: {variable}")
        if variable in PERCENTAGES and not 0 <= value <= 100:
            raise WeatherProviderError(f"Percentage out of range: {variable}")
        if variable in NONNEGATIVE and value < 0:
            raise WeatherProviderError(f"Negative measurement: {variable}")
    return values


def _parse_hourly(data: object, start_date: date, end_date: date) -> dict[str, list[float | None]]:
    if not isinstance(data, dict) or data.get("error"):
        raise WeatherProviderError("Provider did not return weather data")

    hourly = data.get("hourly")
    if not isinstance(hourly, dict) or data.get("utc_offset_seconds") != 0:
        raise WeatherProviderError("Missing UTC hourly data")

    count = ((end_date - start_date).days + 1) * 24
    times = hourly.get("time")
    if not isinstance(times, list) or len(times) != count:
        raise WeatherProviderError("Incomplete hourly series for requested dates")
    start = datetime.combine(start_date, time.min)
    if any(value != (start + index * HOUR).isoformat(timespec="minutes")
           for index, value in enumerate(times)):
        raise WeatherProviderError("Unexpected or duplicate UTC observation time")

    return {
        variable: _validate_measurements(variable, hourly.get(variable), count)
        for variable in HOURLY_VARIABLES
    }


def fetch_and_save_weather(venue: Venue, start_date: date, end_date: date, db: Session) -> int:
    venue_id = venue.id
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "UTC",
    }
    try:
        response = requests.get(WEATHER_API_URL, params=params, timeout=(5, 60))
        response.raise_for_status()
        data = response.json()
    except requests.Timeout as error:
        raise WeatherProviderTimeout("Open-Meteo request timed out") from error
    except (requests.RequestException, ValueError) as error:
        raise WeatherProviderError("Open-Meteo request failed") from error

    measurements = _parse_hourly(data, start_date, end_date)
    start = datetime.combine(start_date, time.min)
    count = ((end_date - start_date).days + 1) * 24
    rows = (
        {
            "venue_id": venue_id,
            "observation_time": start + index * HOUR,
            **{variable: values[index] for variable, values in measurements.items()},
        }
        for index in range(count)
    )
    insert = {"sqlite": sqlite_insert, "postgresql": postgres_insert}[db.get_bind().dialect.name]
    statement = insert(Weather)
    statement = statement.on_conflict_do_update(
        index_elements=[Weather.venue_id, Weather.observation_time],
        set_={variable: statement.excluded[variable] for variable in HOURLY_VARIABLES},
    )
    with db.begin():
        db.execute(statement, list(rows))

    logger.info("Saved %s weather hours for venue %s (%s through %s)",
                count, venue_id, start_date, end_date)
    return count
