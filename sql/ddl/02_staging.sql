CREATE TABLE IF NOT EXISTS staging.building (
  building_row_id        bigserial PRIMARY KEY,
  building_id            text NOT NULL,
  site_id                text,
  primaryspaceusage      text,
  sub_primaryspaceusage  text,
  sqm                    numeric,
  sqft                   numeric,
  timezone               text,
  electricity_flag       text,
  yearbuilt              numeric,
  load_id                bigint NOT NULL
);

CREATE TABLE IF NOT EXISTS staging.weather (
  weather_row_id     bigserial PRIMARY KEY,
  site_id            text,
  timestamp_local    timestamp,
  air_temperature    numeric,
  cloud_coverage     numeric,
  dew_temperature    numeric,
  precip_depth_1hr   numeric,
  precip_depth_6hr   numeric,
  sea_level_pressure numeric,
  wind_direction     numeric,
  wind_speed         numeric,
  source_row_number  bigint NOT NULL,
  load_id            bigint NOT NULL
);

CREATE INDEX IF NOT EXISTS weather_site_ts
  ON staging.weather (site_id, timestamp_local);

CREATE TABLE IF NOT EXISTS staging.meter_reading_long (
  meter_reading_id bigserial PRIMARY KEY,
  building_id      text NOT NULL,
  site_id          text,
  timestamp_local  timestamp,
  reading_text     text,
  reading_value    numeric,
  is_missing       boolean NOT NULL,
  unit             text NOT NULL DEFAULT 'kWh',
  anomaly_iqr      boolean NOT NULL DEFAULT false,
  anomaly_z        boolean NOT NULL DEFAULT false,
  load_id          bigint NOT NULL
);

CREATE INDEX IF NOT EXISTS meter_bldg_ts
  ON staging.meter_reading_long (building_id, timestamp_local);
