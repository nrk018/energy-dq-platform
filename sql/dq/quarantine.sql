-- Rows excluded from analytics.fact_electricity.
-- K2 is high severity but stays in the fact: a missing weather site is flagged, not dropped.
-- V6 sentinels are removed in analytics.weather_hour and are not listed here.

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V1', 'raw.electricity', NULL, NULL, 'timestamp_text', timestamp_text,
       'timestamp did not match YYYY-MM-DD HH:MM:SS'
FROM raw.electricity
WHERE timestamp_text !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$';

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V2', 'staging.meter_reading_long', building_id, timestamp_local,
       'reading_value', coalesce(reading_value::text, ''),
       'negative or non-numeric electricity reading'
FROM staging.meter_reading_long
WHERE invalid_reading OR reading_value < 0;

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V3', 'staging.meter_reading_long', building_id, timestamp_local,
       'timestamp_local', timestamp_local::text, 'timestamp is not on the hour'
FROM staging.meter_reading_long
WHERE EXTRACT(MINUTE FROM timestamp_local) <> 0
   OR EXTRACT(SECOND FROM timestamp_local) <> 0;

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V4', 'staging.meter_reading_long', building_id, timestamp_local,
       'timestamp_local', timestamp_local::text, 'timestamp year is outside 2016-2017'
FROM staging.meter_reading_long
WHERE EXTRACT(YEAR FROM timestamp_local) NOT IN (2016, 2017);

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'K1', 'staging.meter_reading_long', m.building_id, m.timestamp_local,
       'building_id', m.building_id, 'meter building is missing from metadata'
FROM staging.meter_reading_long m
LEFT JOIN staging.building b USING (building_id)
WHERE b.building_id IS NULL;

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'C3', 'staging.meter_reading_long', m.building_id, m.timestamp_local,
       'sqm', b.sqm::text, 'building is missing site or floor area'
FROM staging.meter_reading_long m
JOIN staging.building b USING (building_id)
WHERE b.sqm IS NULL OR b.site_id IS NULL;

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V5', 'staging.meter_reading_long', m.building_id, m.timestamp_local,
       'sqm', b.sqm::text, 'floor area is not positive'
FROM staging.meter_reading_long m
JOIN staging.building b USING (building_id)
WHERE b.sqm IS NULL OR b.sqm <= 0;

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'V1', 'raw.weather', NULL, NULL, 'timestamp_text', timestamp_text,
       'timestamp did not match YYYY-MM-DD HH:MM:SS'
FROM raw.weather
WHERE timestamp_text !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$';

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'U1', 'raw.building', building_id, NULL, 'building_id', building_id,
       'duplicate building_id, the earliest source row was kept'
FROM raw.building
WHERE source_row_number <> (
  SELECT min(source_row_number)
  FROM raw.building AS earlier
  WHERE earlier.building_id = raw.building.building_id
);

INSERT INTO dq.quarantine (
  run_id, rule_id, table_name, building_id, timestamp_local, column_name, original_value, reason
)
SELECT %(run_id)s, 'U2', 'raw.electricity', NULL, NULL, 'timestamp_text', timestamp_text,
       'duplicate electricity timestamp, the earliest source row was kept'
FROM raw.electricity
WHERE source_row_number <> (
  SELECT min(source_row_number)
  FROM raw.electricity AS earlier
  WHERE earlier.timestamp_text = raw.electricity.timestamp_text
);

INSERT INTO dq.gap_log (run_id, rule_id, site_id, building_id, timestamp_local)
SELECT %(run_id)s, 'C4', m.site_id, NULL, m.timestamp_local
FROM (SELECT DISTINCT site_id, timestamp_local FROM staging.meter_reading_long) m
LEFT JOIN staging.weather w USING (site_id, timestamp_local)
WHERE w.site_id IS NULL;
