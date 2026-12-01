INSERT INTO analytics.dim_date (
  date_key, timestamp_local, calendar_date, hour, dow, is_weekend, month, season
)
SELECT
  to_char(ts, 'YYYYMMDDHH24')::bigint,
  ts,
  ts::date,
  EXTRACT(HOUR FROM ts)::smallint,
  EXTRACT(DOW FROM ts)::smallint,
  EXTRACT(DOW FROM ts) IN (0, 6),
  EXTRACT(MONTH FROM ts)::smallint,
  CASE
    WHEN EXTRACT(MONTH FROM ts) IN (12, 1, 2) THEN 'winter'
    WHEN EXTRACT(MONTH FROM ts) IN (3, 4, 5) THEN 'spring'
    WHEN EXTRACT(MONTH FROM ts) IN (6, 7, 8) THEN 'summer'
    ELSE 'autumn'
  END
FROM generate_series(
  timestamp '2016-01-01 00:00:00',
  timestamp '2017-12-31 23:00:00',
  interval '1 hour'
) AS gs(ts);

INSERT INTO analytics.dim_site (site_id, timezone)
SELECT site_id, min(timezone)
FROM staging.building
WHERE building_id IN (SELECT DISTINCT building_id FROM staging.meter_reading_long)
GROUP BY site_id;

INSERT INTO analytics.dim_building (building_id, site_key, primaryspaceusage, sqm, sqft)
SELECT b.building_id, s.site_key, b.primaryspaceusage, b.sqm, b.sqft
FROM staging.building b
JOIN analytics.dim_site s USING (site_id)
WHERE b.building_id IN (SELECT DISTINCT building_id FROM staging.meter_reading_long);

INSERT INTO analytics.fact_electricity (
  building_key, site_key, date_key, reading_value, is_missing, anomaly_iqr, anomaly_z
)
SELECT b.building_key, b.site_key, d.date_key,
       m.reading_value, m.is_missing, m.anomaly_iqr, m.anomaly_z
FROM staging.meter_reading_long m
JOIN analytics.dim_building b USING (building_id)
JOIN analytics.dim_date d ON d.timestamp_local = m.timestamp_local
WHERE NOT EXISTS (
  SELECT 1
  FROM dq.quarantine q
  WHERE q.run_id = %(run_id)s
    AND q.rule_id IN ('V1', 'V2', 'V3', 'V4', 'V5', 'C3', 'U2', 'K1')
    AND q.building_id = m.building_id
    AND (q.timestamp_local IS NULL OR q.timestamp_local = m.timestamp_local)
);

INSERT INTO analytics.weather_hour (
  site_id, timestamp_local, air_temperature, cloud_coverage, dew_temperature,
  precip_depth_1hr, precip_depth_6hr, sea_lvl_pressure, wind_direction, wind_speed
)
SELECT
  site_id,
  timestamp_local,
  CASE WHEN air_temperature BETWEEN -80 AND 60 THEN air_temperature END,
  CASE WHEN cloud_coverage >= 0 AND cloud_coverage < 9 THEN cloud_coverage END,
  dew_temperature,
  CASE WHEN precip_depth_1hr >= 0 THEN precip_depth_1hr END,
  CASE WHEN precip_depth_6hr >= 0 THEN precip_depth_6hr END,
  sea_lvl_pressure,
  CASE WHEN wind_direction BETWEEN 0 AND 360 THEN wind_direction END,
  CASE WHEN wind_speed >= 0 THEN wind_speed END
FROM staging.weather;
