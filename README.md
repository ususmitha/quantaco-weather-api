# Quantaco Weather API - Assessment 1

The API retrieves ten hourly weather metrics from Open-Meteo's Historical Forecast API and stores them by venue and UTC hour. It uses SQLite locally and PostgreSQL on Google Cloud SQL in production.

## Seeded venues

The database initializer synchronizes these venues and city-center coordinates:

| ID | Venue | Latitude | Longitude |
|---:|---|---:|---:|
| 1 | Shimla | 31.1048 | 77.1734 |
| 2 | Mumbai | 19.0760 | 72.8777 |
| 3 | Hyderabad | 17.3850 | 78.4867 |

Existing rows with IDs 1-3 are updated whenever `create_db.py` runs. The API sends the stored coordinates to Open-Meteo when weather is fetched.

## Run locally

Requires Python 3.11. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe create_db.py
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Open the local Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Example requests:

```powershell
curl.exe -fsS http://127.0.0.1:8000/venues
'{"venue_id":1,"start_date":"2024-06-01","end_date":"2024-06-01"}' | curl.exe -fsS -H "Content-Type: application/json" --data-binary "@-" http://127.0.0.1:8000/weather/fetch
curl.exe -fsS http://127.0.0.1:8000/weather/1
```

A one-day request normally saves 24 hourly records. Repeating the request updates the existing venue-hour records instead of inserting duplicates. You can also import [openapi.yaml](openapi.yaml) into Postman.

## Cloud deployment

The production service is deployed to Google Cloud Run:

```text
Project: quantaco-weather-demo
Region: asia-south1
Service: quantaco-weather
URL: https://quantaco-weather-1080228683984.asia-south1.run.app
```

The service requires authentication (`--no-allow-unauthenticated`). To use its Swagger UI securely, open Google Cloud Shell and run:

```bash
gcloud run services proxy quantaco-weather \
  --project=quantaco-weather-demo \
  --region=asia-south1 \
  --port=8080
```

Select **Web Preview > Preview on port 8080**, then add `/docs` to the preview URL. The Swagger `GET /venues` response should list Shimla, Mumbai, and Hyderabad.

Production uses:

- Artifact Registry for commit-tagged container images
- Cloud Run job `weather-init` to create tables and synchronize seeded venues
- Cloud Run service `quantaco-weather` to host the API
- Cloud SQL for PostgreSQL
- Secret Manager secret `weather-database-url` for `DATABASE_URL`
- GitHub OIDC Workload Identity Federation instead of a service-account key

## Tests and SQL checks

Run the test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The PostgreSQL test requires `TEST_POSTGRES_URL` to reference a disposable database. GitHub Actions provides a PostgreSQL service container for this test.

Run [data_quality_checks.sql](data_quality_checks.sql) against the ingestion database for exception and summary checks. It reports orphaned rows, duplicates, missing or out-of-range measurements, incomplete UTC days, and record counts.

## CI/CD

The [GitHub Actions workflow](.github/workflows/pipeline.yml):

1. Runs the **Continuous Integration** job for pushes, pull requests, and manual workflow runs.
2. Runs the **Continuous Deployment** job only after continuous integration passes.
3. Deploys automatically for pushes to `main`.
4. Also supports a manual `workflow_dispatch` deployment from `main`.
5. Builds and pushes an image tagged with the commit SHA.
6. Deploys and executes the `weather-init` Cloud Run job.
7. Deploys the private `quantaco-weather` Cloud Run service with 100% of traffic on the new revision.

The GitHub `production` environment must define:

- `GCP_PROJECT`
- `GCP_REGION`
- `GCP_ARTIFACT_REPOSITORY`
- `GCP_CLOUD_SQL_INSTANCE`
- `GCP_RUNTIME_SERVICE_ACCOUNT`
- `GCP_DEPLOY_SERVICE_ACCOUNT`
- `GCP_WORKLOAD_IDENTITY_PROVIDER`

The Workload Identity Provider condition should restrict authentication to repository `ususmitha/quantaco-weather-api`, branch `refs/heads/main`, environment `production`, and event `push` or `workflow_dispatch`.
