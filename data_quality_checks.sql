-- Exception checks: each query returns only problematic records.
-- Missing provider measurements are reported, not filled.
SELECT w.venue_id, w.observation_time
FROM weather AS w
LEFT JOIN venues AS v ON v.id = w.venue_id
WHERE v.id IS NULL;

SELECT venue_id, observation_time, COUNT(*) AS duplicate_count
FROM weather
GROUP BY venue_id, observation_time
HAVING COUNT(*) > 1;

SELECT venue_id, observation_time
FROM weather
WHERE temperature_2m IS NULL
   OR relative_humidity_2m IS NULL
   OR dew_point_2m IS NULL
   OR apparent_temperature IS NULL
   OR precipitation_probability IS NULL
   OR precipitation IS NULL
   OR rain IS NULL
   OR showers IS NULL
   OR snowfall IS NULL
   OR snow_depth IS NULL;

SELECT venue_id, observation_time
FROM weather
WHERE relative_humidity_2m NOT BETWEEN 0 AND 100
   OR precipitation_probability NOT BETWEEN 0 AND 100
   OR precipitation < 0 OR rain < 0 OR showers < 0
   OR snowfall < 0 OR snow_depth < 0;

-- Check UTC day counts for days that have records.
SELECT venue_id, DATE(observation_time) AS observation_date, COUNT(*) AS hourly_records
FROM weather
GROUP BY venue_id, DATE(observation_time)
HAVING COUNT(*) <> 24
ORDER BY venue_id, observation_date;

-- Summary checks

-- Total count
SELECT COUNT(*) AS total_weather_records FROM weather;

-- Validate weather records by venue
SELECT
    venue_id,
    COUNT(*) AS total_records
FROM weather
GROUP BY venue_id
ORDER BY venue_id;

-- Check for duplicate records
SELECT
    venue_id,
    observation_time,
    COUNT(*) AS duplicate_count
FROM weather
GROUP BY
    venue_id,
    observation_time
HAVING COUNT(*) > 1;

-- Check for duplicate hourly weather records
SELECT
    venue_id,
    observation_time,
    COUNT(*) AS duplicate_count
FROM weather
GROUP BY venue_id, observation_time
HAVING COUNT(*) > 1;

-- Validate missing values
SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN temperature_2m IS NULL THEN 1 ELSE 0 END)
        AS missing_temperature,
    SUM(CASE WHEN relative_humidity_2m IS NULL THEN 1 ELSE 0 END)
        AS missing_humidity
FROM weather;

-- Validate weather measurements within expected ranges
SELECT
    COUNT(*) AS total_records,

    SUM(CASE
        WHEN relative_humidity_2m < 0
          OR relative_humidity_2m > 100
        THEN 1 ELSE 0
    END) AS invalid_humidity,

    SUM(CASE
        WHEN precipitation < 0
        THEN 1 ELSE 0
    END) AS invalid_precipitation,

    SUM(CASE
        WHEN rain < 0
        THEN 1 ELSE 0
    END) AS invalid_rain,

    SUM(CASE
        WHEN snowfall < 0
        THEN 1 ELSE 0
    END) AS invalid_snowfall

FROM weather;

-- Validate hourly data completeness
SELECT
    venue_id,
    DATE(observation_time) AS observation_date,
    COUNT(*) AS hourly_records
FROM weather
GROUP BY
    venue_id,
    DATE(observation_time)
HAVING COUNT(*) <> 24
ORDER BY
    venue_id,
    observation_date;
