-- Each query returns exceptions. Missing provider measurements are reported, not filled.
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
