CREATE TABLE IF NOT EXISTS analytics.dim_date (
  date_key         bigint PRIMARY KEY,
  timestamp_local  timestamp NOT NULL UNIQUE,
  date             date NOT NULL,
  hour             integer NOT NULL,
  dow              integer NOT NULL,
  is_weekend       boolean NOT NULL,
  month            integer NOT NULL,
  year             integer NOT NULL,
  season           text NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_site (
  site_key  bigserial PRIMARY KEY,
  site_id   text NOT NULL UNIQUE,
  timezone  text
);

CREATE TABLE IF NOT EXISTS analytics.dim_building (
  building_key          bigserial PRIMARY KEY,
  building_id           text NOT NULL UNIQUE,
  site_id               text NOT NULL,
  primaryspaceusage     text,
  sub_primaryspaceusage text,
  sqm                   numeric,
  sqft                  numeric,
  timezone              text,
  yearbuilt             numeric
);

CREATE TABLE IF NOT EXISTS analytics.dim_weather (
  weather_key        bigserial PRIMARY KEY,
  site_id            text NOT NULL,
  timestamp_local    timestamp NOT NULL,
  air_temperature    numeric,
  cloud_coverage     numeric,
  dew_temperature    numeric,
  precip_depth_1hr   numeric,
  precip_depth_6hr   numeric,
  sea_level_pressure numeric,
  wind_direction     numeric,
  wind_speed         numeric,
  UNIQUE (site_id, timestamp_local)
);

CREATE TABLE IF NOT EXISTS analytics.fact_electricity (
  fact_id          bigserial PRIMARY KEY,
  building_key     bigint NOT NULL REFERENCES analytics.dim_building (building_key),
  site_key         bigint NOT NULL REFERENCES analytics.dim_site (site_key),
  date_key         bigint NOT NULL REFERENCES analytics.dim_date (date_key),
  weather_key      bigint REFERENCES analytics.dim_weather (weather_key),
  building_id      text NOT NULL,
  site_id          text NOT NULL,
  timestamp_local  timestamp NOT NULL,
  reading_value    numeric,
  is_missing       boolean NOT NULL,
  anomaly_iqr      boolean NOT NULL DEFAULT false,
  anomaly_z        boolean NOT NULL DEFAULT false,
  unit             text NOT NULL,
  run_id           bigint NOT NULL
);
