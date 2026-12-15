# Quantaco Weather API - Assessment 1

The API fetches ten hourly weather metrics from Open-Meteo's Historical Forecast API and saves them by venue and UTC hour. It runs locally on SQLite and supports PostgreSQL for Cloud SQL.

## Run locally

Requires Python 3.11. From the repository root:

```powershell
python -m pip install -r requirements-dev.txt
python create_db.py
python -m uvicorn main:app --reload
```

The initializer synchronizes Shimla, Mumbai, and Hyderabad with their city-center coordinates. Those coordinates are sent to Open-Meteo when weather is fetched. Existing rows with seed IDs 1-3 are updated.

## Try the API

```powershell
'{"venue_id":1,"start_date":"2024-06-01","end_date":"2024-06-01"}' | curl.exe -fsS -H "Content-Type: application/json" --data-binary "@-" http://127.0.0.1:8000/weather/fetch
curl.exe -fsS http://127.0.0.1:8000/weather/1
```

Expect 24 saved hours for this one-day request. Repeating it updates existing rows without inserting duplicates. For Postman, import [openapi.yaml](openapi.yaml) and use `http://127.0.0.1:8000` as the base URL.

## Tests and SQL checks

Run `python -m pytest -q`. The PostgreSQL test requires `TEST_POSTGRES_URL` pointing to a disposable database; GitHub Actions provides one in CI.

Run [data_quality_checks.sql](data_quality_checks.sql) against the ingestion database. The audit queries report duplicate or orphaned rows, missing or out-of-range measurements, and incomplete stored UTC days.

## CI/CD

The [GitHub Actions workflow](.github/workflows/pipeline.yml) runs tests on pushes and pull requests. The production deployment is manually triggered on `main` and requires an Artifact Registry repository, Cloud SQL, GitHub OIDC configuration, and a Secret Manager secret named `weather-database-url`. Configure the `GCP_*` variables listed in the workflow in the GitHub `production` environment before triggering deployment.
