CREATE OR REPLACE VIEW analytics.v_energy AS
SELECT
  f.fact_id,
  f.run_id,
  f.building_id,
  f.site_id,
  f.timestamp_local,
  f.reading_value,
  f.is_missing,
  f.anomaly_iqr,
  f.anomaly_z,
  f.unit,
  d.date,
  d.hour,
  d.dow,
  d.is_weekend,
  d.month,
  d.year,
  d.season,
  b.primaryspaceusage,
  b.sub_primaryspaceusage,
  b.sqm,
  b.sqft,
  b.timezone,
  w.air_temperature,
  w.cloud_coverage,
  w.dew_temperature,
  w.precip_depth_1hr,
  w.precip_depth_6hr,
  w.sea_level_pressure,
  w.wind_direction,
  w.wind_speed
FROM analytics.fact_electricity f
JOIN analytics.dim_date d ON d.date_key = f.date_key
JOIN analytics.dim_building b ON b.building_key = f.building_key
JOIN analytics.dim_site s ON s.site_key = f.site_key
LEFT JOIN analytics.dim_weather w ON w.weather_key = f.weather_key;

CREATE OR REPLACE VIEW analytics.v_dq_health AS
SELECT
  r.run_id,
  r.started_at,
  r.finished_at,
  r.status,
  r.run_score,
  r.rows_quarantine,
  r.rows_fact,
  r.rules_executed,
  r.duration_seconds,
  rr.rule_id,
  rr.rule_name,
  rr.dimension,
  rr.table_name,
  rr.column_name,
  rr.severity,
  rr.weight,
  rr.stage,
  rr.tested_count,
  rr.failed_count,
  rr.pass_rate,
  rr.disposition
FROM dq.pipeline_run r
JOIN dq.rule_result rr ON rr.run_id = r.run_id;

CREATE OR REPLACE VIEW analytics.v_dq_latest AS
SELECT h.*
FROM analytics.v_dq_health h
WHERE h.status = 'success'
  AND h.run_id = (
    SELECT max(run_id) FROM dq.pipeline_run WHERE status = 'success'
  );
