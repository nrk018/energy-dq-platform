# Data dictionary

Units and transforms below match the DDL and the loader. `kWh` is the published electricity unit. This profile did not re-derive it.

## staging.building

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| building_id | text | metadata.building_id | trim, first row kept | U1, K1, K3 |
| site_id | text | metadata.site_id | blank to null | C3, K2 |
| primaryspaceusage | text | metadata.primaryspaceusage | blank to null | |
| sub_primaryspaceusage | text | metadata.sub_primaryspaceusage | blank to null | |
| sqm | numeric | metadata.sqm | `staging.to_num` | C3, V5, K4 |
| sqft | numeric | metadata.sqft | `staging.to_num` | K4 |
| lat | numeric | metadata.lat | `staging.to_num` | |
| lng | numeric | metadata.lng | `staging.to_num` | |
| timezone | text | metadata.timezone | blank to null | |
| electricity_flag | text | metadata.electricity | blank to null. Token `Yes` means the meter column exists | K3 |
| industry | text | metadata.industry | blank to null | |
| yearbuilt | numeric | metadata.yearbuilt | `staging.to_num` | |
| source_row_number | bigint | load | first source row for that building | U1 |

## staging.weather

Eagle and Mouse only. Raw weather still holds every site.

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| site_id | text | weather.site_id | | U3, K2 |
| timestamp_local | timestamp | weather.timestamp | parsed, no time zone | C4, V1, U3 |
| air_temperature | numeric | airTemperature | text to numeric | V6 |
| cloud_coverage | numeric | cloudCoverage | text to numeric. 9 is cleared in analytics | V6 |
| dew_temperature | numeric | dewTemperature | text to numeric | |
| precip_depth_1hr | numeric | precipDepth1HR | text to numeric. Negative values are cleared in analytics | V6 |
| precip_depth_6hr | numeric | precipDepth6HR | text to numeric. Negative values are cleared in analytics | V6 |
| sea_lvl_pressure | numeric | seaLvlPressure | text to numeric | |
| wind_direction | numeric | windDirection | text to numeric | V6 |
| wind_speed | numeric | windSpeed | text to numeric | V6 |

## staging.meter_reading_long

One row per allow-list building and source hour, including blank cells.

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| building_id | text | electricity column name | unpivot | K1, U2 |
| site_id | text | staging.building | join | K2 |
| timestamp_local | timestamp | electricity timestamp | parsed, no time zone | C1, C5, V1, V3, V4 |
| reading_value | numeric | cell text | null when blank or not numeric | C2, V2, A1, A2 |
| is_missing | boolean | cell text | true when blank | C2 |
| invalid_reading | boolean | cell text | true when non-blank and not numeric | V2 |
| unit | text | none | constant `kWh` as published | |
| anomaly_iqr | boolean | reading_value | IQR fence within building, at least 24 values, IQR > 0 | A1 |
| anomaly_z | boolean | reading_value | robust z-score above 3 using median and MAD | A2 |

## analytics

`dim_date` is one row per hour from 2016-01-01 00:00 through 2017-12-31 23:00. `season` is December–February winter, March–May spring, June–August summer, otherwise autumn. `is_weekend` is Sunday or Saturday.

`dim_site` and `dim_building` are the allow-list buildings. `fact_electricity` keeps medium and low failures, including null readings and anomaly flags. It omits rows quarantined by V1, V2, V3, V4, V5, C3, U2, or K1.

`weather_hour` copies subset weather and stores null for cloud cover outside 0–8, negative precipitation, air temperature outside -80 to 60, wind speed below 0, and wind direction outside 0–360.

`v_energy` is the fact joined to the dimensions and cleaned weather. Blank primary use is shown as `Unknown` only in that view.

`v_dq_health` is `dq.rule_result` joined to `dq.pipeline_run`.

Scores use weights critical 4, high 3, medium 2, low 1. A rule with no tested rows is omitted. Column score and table score are weighted averages of pass rates. Run score weights each table score by that table's row count. `run_score` is the pre-clean score. `post_run_score` is the same formula after quarantine and weather-sentinel clearing.

## analytics.dim_date

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| date_key | bigint | timestamp_local | YYYYMMDDHH | |
| timestamp_local | timestamp | generated hour | 2016-01-01 00:00 through 2017-12-31 23:00, no time zone | |
| calendar_date | date | timestamp_local | date part | |
| hour | smallint | timestamp_local | 0–23 | |
| dow | smallint | timestamp_local | PostgreSQL `dow`, Sunday 0 | |
| is_weekend | boolean | dow | Saturday or Sunday | |
| month | smallint | timestamp_local | 1–12 | |
| season | text | month | Dec–Feb winter, Mar–May spring, Jun–Aug summer, otherwise autumn | |

## analytics.dim_site

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| site_key | integer | generated | identity | |
| site_id | text | staging.building | distinct allow-list sites | K2 |
| timezone | text | staging.building | one zone per site | |

## analytics.dim_building

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| building_key | integer | generated | identity | |
| building_id | text | staging.meter allow-list | | K1 |
| site_key | integer | dim_site | foreign key | |
| primaryspaceusage | text | staging.building | null stays null | |
| sqm | numeric | staging.building | intensity denominator | C3, V5 |
| sqft | numeric | staging.building | | K4 |

## analytics.fact_electricity

Grain is one row per building and hour. Primary key `(building_key, date_key)`.

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| building_key | integer | dim_building | foreign key | |
| site_key | integer | dim_site | foreign key | |
| date_key | bigint | dim_date | foreign key | |
| reading_value | numeric | staging.meter_reading_long | nulls kept; quarantined critical and high meter rows omitted | C2, V2, A1, A2 |
| is_missing | boolean | staging | copied | C2 |
| anomaly_iqr | boolean | staging | copied | A1 |
| anomaly_z | boolean | staging | copied | A2 |

## analytics.weather_hour

| Column | Type | Source | Transform | Rules |
| --- | --- | --- | --- | --- |
| site_id | text | staging.weather | Eagle and Mouse | U3, K2 |
| timestamp_local | timestamp | staging.weather | | C4, U3 |
| air_temperature | numeric | staging.weather | null outside −80 to 60 | V6 |
| cloud_coverage | numeric | staging.weather | kept only when `>= 0` and `< 9` | V6 |
| dew_temperature | numeric | staging.weather | unchanged | |
| precip_depth_1hr | numeric | staging.weather | null when negative, including −1 | V6 |
| precip_depth_6hr | numeric | staging.weather | null when negative, including −1 | V6 |
| sea_lvl_pressure | numeric | seaLvlPressure | unchanged | |
| wind_direction | numeric | staging.weather | null outside 0–360 | V6 |
| wind_speed | numeric | staging.weather | null when negative | V6 |

## dq.pipeline_run

| Column | Type | Nullable | Description |
| --- | --- | --- | --- |
| run_id | bigint | NO | One row per execution |
| started_at | timestamptz | NO | Start |
| finished_at | timestamptz | YES | Finish |
| status | text | NO | running, success, or failed |
| git_sha | text | YES | HEAD at start; null when the repo has no commit |
| subset_file | text | YES | Allow-list path |
| rows_raw | jsonb | YES | Raw table counts |
| rows_staging | jsonb | YES | Staging table counts |
| rows_quarantine | bigint | YES | Quarantine rows for this run |
| rows_fact | bigint | YES | `fact_electricity` count after publish |
| rules_executed | integer | YES | Distinct rule ids |
| run_score | numeric | YES | Pre-clean run score, 0–1 |
| post_run_score | numeric | YES | Post-clean run score, 0–1 |
| duration_seconds | numeric | YES | Wall time |
| error_message | text | YES | Set when status is failed |

## dq.rule_result

| Column | Type | Nullable | Description |
| --- | --- | --- | --- |
| result_id | bigint | NO | Identity |
| run_id | bigint | NO | Pipeline run |
| rule_id | text | NO | C1–C5, V1–V6, U1–U3, K1–K4, A1, A2 |
| stage | text | NO | pre or post |
| table_name | text | NO | Table the rule scores |
| column_name | text | NO | Column the rule scores |
| severity | text | NO | critical, high, medium, or low |
| tested_count | bigint | NO | Rows evaluated |
| failed_count | bigint | NO | Rows that failed |
| pass_rate | numeric | YES | `1 - failed/tested`; null when tested is 0 |

## dq.column_score

| Column | Type | Description |
| --- | --- | --- |
| run_id | bigint | Pipeline run |
| stage | text | pre or post |
| table_name | text | Logical table |
| column_name | text | Column |
| score | numeric | Severity-weighted average of pass rates |

## dq.table_score

| Column | Type | Description |
| --- | --- | --- |
| run_id | bigint | Pipeline run |
| stage | text | pre or post |
| table_name | text | Logical table |
| score | numeric | Severity-weighted average of pass rates |
| row_count | bigint | Row weight used in the run score |

## dq.quarantine

| Column | Type | Description |
| --- | --- | --- |
| quarantine_id | bigint | Identity |
| run_id | bigint | Pipeline run |
| rule_id | text | Rule that excluded the row from the fact |
| table_name | text | Source table |
| building_id | text | Building, when known |
| timestamp_local | timestamp | Hour, when the failure is hourly |
| column_name | text | Column that failed |
| original_value | text | Value that failed |
| reason | text | Short reason |

## dq.gap_log

| Column | Type | Description |
| --- | --- | --- |
| run_id | bigint | Pipeline run |
| rule_id | text | Gap rule, C4 for missing site-hours |
| site_id | text | Site |
| building_id | text | Building, when the gap is at meter grain |
| timestamp_local | timestamp | Missing hour |
