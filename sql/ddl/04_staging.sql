CREATE FUNCTION staging.to_num(value text) RETURNS numeric
LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE
    WHEN btrim(value) ~ '^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$'
      THEN btrim(value)::numeric
  END
$$;

CREATE TABLE staging.building (
  building_id           text PRIMARY KEY,
  site_id               text,
  primaryspaceusage     text,
  sub_primaryspaceusage text,
  sqm                   numeric,
  sqft                  numeric,
  lat                   numeric,
  lng                   numeric,
  timezone              text,
  electricity_flag      text,
  industry              text,
  yearbuilt             numeric,
  source_row_number     bigint
);

CREATE TABLE staging.weather (
  site_id            text NOT NULL,
  timestamp_local    timestamp NOT NULL,
  air_temperature    numeric,
  cloud_coverage     numeric,
  dew_temperature    numeric,
  precip_depth_1hr   numeric,
  precip_depth_6hr   numeric,
  sea_lvl_pressure   numeric,
  wind_direction     numeric,
  wind_speed         numeric,
  PRIMARY KEY (site_id, timestamp_local)
);

CREATE TABLE staging.meter_reading_long (
  building_id      text NOT NULL,
  site_id          text,
  timestamp_local  timestamp NOT NULL,
  reading_value    numeric,
  is_missing       boolean NOT NULL,
  invalid_reading  boolean NOT NULL,
  unit             text NOT NULL DEFAULT 'kWh',
  anomaly_iqr      boolean NOT NULL DEFAULT false,
  anomaly_z        boolean NOT NULL DEFAULT false,
  PRIMARY KEY (building_id, timestamp_local)
);

CREATE INDEX staging_meter_site_time_idx
  ON staging.meter_reading_long (site_id, timestamp_local);
