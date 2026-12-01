# Power BI

Power BI Desktop does not run on macOS. Build the report on Windows against database `energy_dq`, or import CSV exports of the views if the connector cannot reach Postgres.

Use these views:

- `analytics.v_energy` for page 1
- `analytics.v_dq_health` for page 2

Default date range is the measured span, 1 Jan 2016 through 31 Dec 2017. Shared filters: site, building, primary use, date.

## Page 1, energy

Top filter bar. Left: line of daily total kWh. Right: bar of mean kWh by hour. Bottom: weekday vs weekend bars, median intensity by primary use, and a table of 15 buildings with the highest IQR anomaly share.

```dax
Total kWh = SUM ( fact_electricity[reading_value] )
Hours observed = COUNTROWS ( FILTER ( fact_electricity, NOT ISBLANK ( fact_electricity[reading_value] ) ) )
kWh per observed hour = DIVIDE ( [Total kWh], [Hours observed] )
Intensity = DIVIDE ( [kWh per observed hour], SELECTEDVALUE ( dim_building[sqm] ) )
```

Do not sum intensity. Use `kWh per observed hour` divided by `sqm`.

## Page 2, data health

Cards for run score and quarantined rows. Bar of table scores. Table of column scores. Stacked bar of failed rows by rule and severity. Line of pre vs post pass rate by rule. Matrix of missing hours from `dq.gap_log` if the row count stays readable.

```dax
Run score = MAX ( pipeline_run[run_score] )
Fail rate = DIVIDE ( SUM ( rule_result[failed_count] ), SUM ( rule_result[tested_count] ) )
Quarantined rows = MAX ( pipeline_run[rows_quarantine] )
```

Filter the score cards to the latest successful `run_id`. Selecting a rule should filter buildings for rules stored at building grain. `dq.gap_log` holds the C4 missing site-hours.
