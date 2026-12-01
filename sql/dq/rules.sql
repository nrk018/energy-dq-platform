-- Executable data-quality checks. The loader splits on the rule marker below.
-- Each block returns columns tested and failed.
-- stage "both" is run against the pre table, then again with post-table
-- substituted when that header is present.

-- @@rule
-- id: C1
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: timestamp_local
-- severity: medium
WITH bounds AS (
  SELECT timestamp '2016-01-01 00:00:00' AS start_ts,
         timestamp '2017-12-31 23:00:00' AS end_ts
),
buildings AS (
  SELECT DISTINCT building_id FROM staging.meter_reading_long
),
expected AS (
  SELECT b.building_id, gs.ts
  FROM buildings b
  CROSS JOIN bounds
  CROSS JOIN LATERAL generate_series(bounds.start_ts, bounds.end_ts, interval '1 hour') AS gs(ts)
)
SELECT count(*)::bigint AS tested,
       count(*) FILTER (WHERE m.building_id IS NULL)::bigint AS failed
FROM expected e
LEFT JOIN staging.meter_reading_long m
  ON m.building_id = e.building_id
 AND m.timestamp_local = e.ts;

-- @@rule
-- id: C2
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: reading_value
-- severity: medium
SELECT count(*)::bigint AS tested,
       count(*) FILTER (WHERE is_missing)::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: C3
-- stage: both
-- table: staging.building
-- column: sqm
-- severity: high
SELECT count(*)::bigint AS tested,
       count(*) FILTER (
         WHERE b.building_id IS NULL OR b.sqm IS NULL OR b.site_id IS NULL
       )::bigint AS failed
FROM (SELECT DISTINCT building_id FROM staging.meter_reading_long) m
LEFT JOIN staging.building b USING (building_id);

-- @@rule
-- id: C4
-- stage: both
-- table: staging.weather
-- column: timestamp_local
-- severity: medium
SELECT count(*)::bigint AS tested,
       count(*) FILTER (WHERE w.site_id IS NULL)::bigint AS failed
FROM (SELECT DISTINCT site_id, timestamp_local FROM staging.meter_reading_long) m
LEFT JOIN staging.weather w USING (site_id, timestamp_local);

-- @@rule
-- id: C5
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: timestamp_local
-- severity: low
SELECT 1::bigint AS tested,
       CASE
         WHEN max(timestamp_local) = timestamp '2017-12-31 23:00:00' THEN 0
         ELSE 1
       END::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: V1
-- stage: both
-- table: raw.electricity
-- column: timestamp_text
-- severity: critical
SELECT (
  (SELECT count(*) FROM raw.electricity)
  + (SELECT count(*) FROM raw.weather)
)::bigint AS tested,
(
  (SELECT count(*) FROM raw.electricity
    WHERE timestamp_text !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$')
  + (SELECT count(*) FROM raw.weather
    WHERE timestamp_text !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$')
)::bigint AS failed;

-- @@rule
-- id: V2
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: reading_value
-- severity: high
SELECT count(*) FILTER (WHERE NOT is_missing)::bigint AS tested,
       count(*) FILTER (WHERE invalid_reading OR reading_value < 0)::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: V3
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: timestamp_local
-- severity: high
SELECT count(*)::bigint AS tested,
       count(*) FILTER (
         WHERE EXTRACT(MINUTE FROM timestamp_local) <> 0
            OR EXTRACT(SECOND FROM timestamp_local) <> 0
       )::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: V4
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: timestamp_local
-- severity: critical
SELECT count(*)::bigint AS tested,
       count(*) FILTER (
         WHERE EXTRACT(YEAR FROM timestamp_local) NOT IN (2016, 2017)
       )::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: V5
-- stage: both
-- table: staging.building
-- column: sqm
-- severity: high
SELECT count(*)::bigint AS tested,
       count(*) FILTER (WHERE b.sqm IS NULL OR b.sqm <= 0)::bigint AS failed
FROM (SELECT DISTINCT building_id FROM staging.meter_reading_long) m
JOIN staging.building b USING (building_id);

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: air_temperature
-- severity: medium
SELECT count(air_temperature)::bigint AS tested,
       count(*) FILTER (
         WHERE air_temperature IS NOT NULL
           AND (air_temperature < -80 OR air_temperature > 60)
       )::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: cloud_coverage
-- severity: medium
SELECT count(cloud_coverage)::bigint AS tested,
       count(*) FILTER (
         WHERE cloud_coverage IS NOT NULL
           AND (cloud_coverage < 0 OR cloud_coverage >= 9)
       )::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: wind_speed
-- severity: medium
SELECT count(wind_speed)::bigint AS tested,
       count(*) FILTER (WHERE wind_speed IS NOT NULL AND wind_speed < 0)::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: wind_direction
-- severity: medium
SELECT count(wind_direction)::bigint AS tested,
       count(*) FILTER (
         WHERE wind_direction IS NOT NULL
           AND (wind_direction < 0 OR wind_direction > 360)
       )::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: precip_depth_1hr
-- severity: medium
SELECT count(precip_depth_1hr)::bigint AS tested,
       count(*) FILTER (
         WHERE precip_depth_1hr IS NOT NULL AND precip_depth_1hr < 0
       )::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: V6
-- stage: both
-- table: staging.weather
-- post-table: analytics.weather_hour
-- column: precip_depth_6hr
-- severity: medium
SELECT count(precip_depth_6hr)::bigint AS tested,
       count(*) FILTER (
         WHERE precip_depth_6hr IS NOT NULL AND precip_depth_6hr < 0
       )::bigint AS failed
FROM staging.weather;

-- @@rule
-- id: U1
-- stage: both
-- table: raw.building
-- column: building_id
-- severity: critical
SELECT count(*)::bigint AS tested,
       (count(*) - count(DISTINCT building_id))::bigint AS failed
FROM raw.building;

-- @@rule
-- id: U2
-- stage: both
-- table: raw.electricity
-- column: timestamp_text
-- severity: critical
SELECT count(*)::bigint AS tested,
       (count(*) - count(DISTINCT timestamp_text))::bigint AS failed
FROM raw.electricity;

-- @@rule
-- id: U3
-- stage: both
-- table: raw.weather
-- column: site_id,timestamp_text
-- severity: high
SELECT count(*)::bigint AS tested,
       (count(*) - count(DISTINCT (site_id, timestamp_text)))::bigint AS failed
FROM raw.weather;

-- @@rule
-- id: K1
-- stage: both
-- table: staging.meter_reading_long
-- column: building_id
-- severity: critical
SELECT count(DISTINCT m.building_id)::bigint AS tested,
       count(DISTINCT m.building_id) FILTER (WHERE b.building_id IS NULL)::bigint AS failed
FROM staging.meter_reading_long m
LEFT JOIN staging.building b USING (building_id);

-- @@rule
-- id: K2
-- stage: both
-- table: staging.meter_reading_long
-- column: site_id
-- severity: high
SELECT count(*)::bigint AS tested,
       count(*) FILTER (WHERE w.site_id IS NULL)::bigint AS failed
FROM (SELECT DISTINCT site_id FROM staging.meter_reading_long) m
LEFT JOIN (SELECT DISTINCT site_id FROM staging.weather) w USING (site_id);

-- @@rule
-- id: K3
-- stage: both
-- table: staging.building
-- column: electricity_flag
-- severity: medium
WITH ids AS (
  SELECT building_id FROM staging.building
  UNION
  SELECT building_id FROM raw.meter_column
)
SELECT count(*)::bigint AS tested,
       count(*) FILTER (
         WHERE (coalesce(b.electricity_flag, '') = 'Yes')
            IS DISTINCT FROM (c.building_id IS NOT NULL)
       )::bigint AS failed
FROM ids i
LEFT JOIN staging.building b USING (building_id)
LEFT JOIN raw.meter_column c USING (building_id);

-- @@rule
-- id: K4
-- stage: both
-- table: staging.building
-- column: sqft
-- severity: medium
SELECT count(*) FILTER (
         WHERE sqm IS NOT NULL AND sqft IS NOT NULL AND sqm <> 0
       )::bigint AS tested,
       count(*) FILTER (
         WHERE sqm IS NOT NULL AND sqft IS NOT NULL AND sqm <> 0
           AND (sqft / sqm < 10 OR sqft / sqm > 11)
       )::bigint AS failed
FROM staging.building
WHERE building_id IN (SELECT DISTINCT building_id FROM staging.meter_reading_long);

-- @@rule
-- id: A1
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: reading_value
-- severity: medium
SELECT count(reading_value)::bigint AS tested,
       count(*) FILTER (WHERE anomaly_iqr)::bigint AS failed
FROM staging.meter_reading_long;

-- @@rule
-- id: A2
-- stage: both
-- table: staging.meter_reading_long
-- post-table: analytics.v_meter
-- column: reading_value
-- severity: medium
SELECT count(reading_value)::bigint AS tested,
       count(*) FILTER (WHERE anomaly_z)::bigint AS failed
FROM staging.meter_reading_long;
