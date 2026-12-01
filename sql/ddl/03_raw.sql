CREATE TABLE raw.building (
  load_id              bigint NOT NULL,
  source_file          text NOT NULL,
  source_row_number    bigint NOT NULL,
  building_id          text,
  site_id              text,
  building_id_kaggle   text,
  site_id_kaggle       text,
  primaryspaceusage    text,
  sub_primaryspaceusage text,
  sqm                  text,
  sqft                 text,
  lat                  text,
  lng                  text,
  timezone             text,
  electricity          text,
  hotwater             text,
  chilledwater         text,
  steam                text,
  water                text,
  irrigation           text,
  solar                text,
  gas                  text,
  industry             text,
  subindustry          text,
  heatingtype          text,
  yearbuilt            text,
  date_opened          text,
  numberoffloors       text,
  occupants            text,
  energystarscore      text,
  eui                  text,
  site_eui             text,
  source_eui           text,
  leed_level           text,
  rating               text
);

CREATE TABLE raw.weather (
  load_id            bigint NOT NULL,
  source_file        text NOT NULL,
  source_row_number  bigint NOT NULL,
  timestamp_text     text,
  site_id            text,
  airtemperature     text,
  cloudcoverage      text,
  dewtemperature     text,
  precipdepth1hr     text,
  precipdepth6hr     text,
  sealevelpressure   text,
  winddirection      text,
  windspeed          text
);

-- One row per building column in the wide electricity file, including sites
-- that are not in this run's allow-list. Cell values for other sites are not loaded.
CREATE TABLE raw.meter_column (
  building_id text PRIMARY KEY
);

-- raw.electricity is created by the loader with the allow-list columns as text.
