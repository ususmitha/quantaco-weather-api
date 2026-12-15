import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
import requests
from fastapi.testclient import TestClient
from openapi_schema_validator import OAS30Validator
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from database import Base
from create_db import seed_venues
from main import app, get_db
from models import Venue
from weather_service import HOURLY_VARIABLES, WEATHER_API_URL

REQUEST = {"venue_id": 1, "start_date": "2024-06-01", "end_date": "2024-06-02"}
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def contract():
    spec, base_uri = read_from_filename(str(ROOT / "openapi.yaml"))
    validate(spec, base_uri=base_uri)
    return spec["paths"]["/weather/fetch"]["post"]


@pytest.fixture
def api(tmp_path):
    database = create_engine(f"sqlite:///{tmp_path / 'weather.db'}")
    try:
        yield from api_with_engine(database)
    finally:
        database.dispose()


def api_with_engine(database):
    Base.metadata.create_all(database)
    sessions = sessionmaker(bind=database, expire_on_commit=False)
    with sessions.begin() as db:
        db.add(Venue(id=1, name="Venue1", latitude=52.52, longitude=13.41))

    def override_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            yield client, database
    finally:
        app.dependency_overrides.pop(get_db)


def test_seed_venues_inserts_missing_and_updates_existing(tmp_path):
    database = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(database)
    sessions = sessionmaker(bind=database, expire_on_commit=False)
    with sessions.begin() as db:
        db.add(Venue(id=1, name="Venue1", latitude=52.52, longitude=13.41))
    with sessions.begin() as db:
        seed_venues(db)
    with sessions() as db:
        venues = db.scalars(select(Venue).order_by(Venue.id)).all()

    assert [
        (venue.id, venue.name, venue.latitude, venue.longitude)
        for venue in venues
    ] == [
        (1, "Shimla", 31.1048, 77.1734),
        (2, "Mumbai", 19.076, 72.8777),
        (3, "Hyderabad", 17.385, 78.4867),
    ]


@pytest.fixture(params=["sqlite", "postgresql"])
def upsert_api(request):
    if request.param == "sqlite":
        yield request.getfixturevalue("api")
        return
    url = os.environ.get("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URL to test the PostgreSQL upsert")
    database = create_engine(url)
    schema = f"weather_{uuid4().hex}"
    try:
        with database.begin() as connection:
            connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        isolated = database.execution_options(schema_translate_map={None: schema})
        yield from api_with_engine(isolated)
    finally:
        with database.begin() as connection:
            connection.exec_driver_sql(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        database.dispose()


@pytest.fixture
def provider(monkeypatch):
    start = datetime(2024, 6, 1)
    hourly = {key: [5] * 48 for key in HOURLY_VARIABLES}
    hourly["time"] = [(start + timedelta(hours=index)).isoformat(timespec="minutes") for index in range(48)]

    def get(url, *, params, timeout):
        assert url == WEATHER_API_URL
        assert params["latitude"] == 52.52
        assert params["longitude"] == 13.41
        assert params["timezone"] == "UTC"
        assert params["start_date"] == REQUEST["start_date"]
        assert params["end_date"] == REQUEST["end_date"]
        assert set(params["hourly"].split(",")) == {
            "temperature_2m", "relative_humidity_2m", "dew_point_2m", "apparent_temperature",
            "precipitation_probability", "precipitation", "rain", "showers", "snowfall", "snow_depth",
        }
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps({"hourly": hourly, "utc_offset_seconds": 0}).encode()
        return response

    monkeypatch.setattr("weather_service.requests.get", get)
    return hourly


def test_ingestion_and_repeated_range(upsert_api, provider, contract):
    client, _ = upsert_api
    OAS30Validator(contract["requestBody"]["content"]["application/json"]["schema"]).validate(REQUEST)
    first = client.post("/weather/fetch", json=REQUEST)
    assert first.status_code == 200
    assert first.json() == {
        **REQUEST, "status": "success", "message": "Weather data fetched and saved successfully",
        "venue_name": "Venue1", "records_saved": 48,
    }
    OAS30Validator(contract["responses"]["200"]["content"]["application/json"]["schema"]).validate(first.json())

    provider["temperature_2m"][0] = -12.5
    provider["snow_depth"][0] = None
    second = client.post("/weather/fetch", json=REQUEST)
    assert second.status_code == 200
    assert second.json()["records_saved"] == 48
    stored = client.get("/weather/1").json()
    assert stored["records_count"] == 48
    assert stored["weather_records"][0] == {
        **dict.fromkeys(HOURLY_VARIABLES, 5),
        "temperature_2m": -12.5, "snow_depth": None, "observation_time": "2024-06-01T00:00:00",
    }
    assert stored["weather_records"][-1]["observation_time"] == "2024-06-02T23:00:00"


@pytest.mark.parametrize(("fields", "status"), [
    ({"venue_id": 2}, 404),
    ({"venue_id": False}, 422),
    ({"end_date": "2024-05-01"}, 422),
    ({"start_date": "2024-02-30"}, 422),
    ({"start_date": "2024-06-01T00:00:00"}, 422),
])
def test_invalid_requests_do_not_call_provider(api, monkeypatch, fields, status):
    def unexpected_call(*args, **kwargs):
        pytest.fail("The provider was called for an invalid request")

    monkeypatch.setattr("weather_service.requests.get", unexpected_call)
    client, _ = api
    assert client.post("/weather/fetch", json=REQUEST | fields).status_code == status


@pytest.mark.parametrize("defect", ["duplicate", "missing", "short", "range", "infinite"])
def test_malformed_provider_data_does_not_write(api, provider, defect):
    client, _ = api
    if defect == "duplicate":
        provider["time"][-1] = provider["time"][-2]
    elif defect == "missing":
        del provider["snow_depth"]
    elif defect == "short":
        provider["rain"].pop()
    elif defect == "range":
        provider["precipitation_probability"][-1] = 101
    else:
        provider["temperature_2m"][-1] = float("inf")
    assert client.post("/weather/fetch", json=REQUEST).status_code == 502
    assert client.get("/weather/1").json()["records_count"] == 0


@pytest.mark.parametrize(("error", "status"), [(requests.Timeout, 504), (requests.ConnectionError, 502)])
def test_upstream_errors_are_safe(api, monkeypatch, error, status):
    def fail(*args, **kwargs):
        raise error("internal provider details")

    monkeypatch.setattr("weather_service.requests.get", fail)
    client, _ = api
    response = client.post("/weather/fetch", json=REQUEST)
    assert response.status_code == status
    assert "internal provider details" not in response.json()["detail"]


def test_failed_write_rolls_back(api, provider):
    client, database = api

    def fail_after_write(connection, cursor, statement, *args):
        if statement.startswith("INSERT INTO weather"):
            raise OperationalError(statement, None, Exception("internal database details"))

    event.listen(database, "after_cursor_execute", fail_after_write)
    response = client.post("/weather/fetch", json=REQUEST)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database operation failed"}
    assert client.get("/weather/1").json()["records_count"] == 0


def test_sql_audits_clean_data_and_flags_bad_rows(api, provider):
    client, database = api
    assert client.post("/weather/fetch", json=REQUEST).status_code == 200
    sql = (ROOT / "data_quality_checks.sql").read_text()
    exception_sql, _ = sql.split("-- Summary checks", maxsplit=1)
    queries = [query for query in sql.split(";") if query.strip()]
    exception_count = len([query for query in exception_sql.split(";") if query.strip()])
    with database.begin() as connection:
        results = [connection.exec_driver_sql(query).fetchall() for query in queries]
        assert all(not rows for rows in results[:exception_count])
        connection.exec_driver_sql("UPDATE weather SET snow_depth = NULL, precipitation_probability = 101")
        connection.exec_driver_sql("DELETE FROM weather WHERE id = 1")
        assert [
            len(connection.exec_driver_sql(query).fetchall())
            for query in queries[:exception_count]
        ] == [0, 0, 47, 47, 1]
