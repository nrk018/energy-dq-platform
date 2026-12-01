"""Data dictionary for staging, analytics, and dq columns."""

from psycopg.rows import dict_row

from src.db import ROOT, connect

DESCRIPTIONS = {
    "staging.building.building_row_id": "Surrogate key for the staging building row.",
    "staging.building.building_id": "Source building_id. Not unique in this table so a duplicate can be detected.",
    "staging.building.site_id": "Source site_id.",
    "staging.building.primaryspaceusage": "Energy Star primary use. Null stays null.",
    "staging.building.sub_primaryspaceusage": "Energy Star subcategory.",
    "staging.building.sqm": "Floor area in square meters. Intensity uses this column.",
    "staging.building.sqft": "Floor area in square feet. Checked against sqm by rule K4.",
    "staging.building.timezone": "IANA timezone string from metadata. Not applied as an offset.",
    "staging.building.electricity_flag": "Metadata electricity column. The observed tokens are Yes and blank.",
    "staging.building.yearbuilt": "Year built, parsed from text. Null when blank or non-numeric.",
    "staging.building.load_id": "pipeline_run.run_id that loaded the row.",
    "staging.weather.weather_row_id": "Surrogate key.",
    "staging.weather.site_id": "Weather site_id.",
    "staging.weather.timestamp_local": "Local clock timestamp without time zone.",
    "staging.weather.air_temperature": "Degrees Celsius, as published.",
    "staging.weather.cloud_coverage": "Numeric cloud code. 9 is a sentinel, kept here and nulled in analytics.",
    "staging.weather.dew_temperature": "Dew point in degrees Celsius.",
    "staging.weather.precip_depth_1hr": "One-hour precipitation depth. -1 is a sentinel, kept here.",
    "staging.weather.precip_depth_6hr": "Six-hour precipitation depth. -1 is a sentinel, kept here.",
    "staging.weather.sea_level_pressure": "Sea-level pressure.",
    "staging.weather.wind_direction": "Wind direction in degrees.",
    "staging.weather.wind_speed": "Wind speed.",
    "staging.weather.source_row_number": "Row order from the weather CSV. U3 keeps the lowest number.",
    "staging.weather.load_id": "pipeline_run.run_id that loaded the row.",
    "staging.meter_reading_long.meter_reading_id": "Surrogate key.",
    "staging.meter_reading_long.building_id": "Electricity column name, one building.",
    "staging.meter_reading_long.site_id": "Site from metadata. Null when the building is not in metadata.",
    "staging.meter_reading_long.timestamp_local": "Parsed local timestamp. Null when the source string does not match YYYY-MM-DD HH:MM:SS.",
    "staging.meter_reading_long.reading_text": "Original cell text. Null when the cell is blank.",
    "staging.meter_reading_long.reading_value": "Numeric reading. Null when blank or non-numeric. Unit is the published kWh label.",
    "staging.meter_reading_long.is_missing": "True when the source cell is blank. Blank cells are kept.",
    "staging.meter_reading_long.unit": "Published unit label, kWh. Not re-derived.",
    "staging.meter_reading_long.anomaly_iqr": "True when the value is outside the building Tukey fence and the building has at least 24 non-null points and a positive IQR.",
    "staging.meter_reading_long.anomaly_z": "True when the robust z-score exceeds 3 and MAD is positive.",
    "staging.meter_reading_long.load_id": "pipeline_run.run_id that loaded the row.",
    "analytics.dim_date.date_key": "Hour key YYYYMMDDHH.",
    "analytics.dim_date.timestamp_local": "Local hour from 2016-01-01 00:00 through 2017-12-31 23:00.",
    "analytics.dim_date.date": "Calendar date of the local hour.",
    "analytics.dim_date.hour": "Hour of day, 0-23.",
    "analytics.dim_date.dow": "PostgreSQL day of week, Sunday 0.",
    "analytics.dim_date.is_weekend": "True for Sunday and Saturday.",
    "analytics.dim_date.month": "Month number.",
    "analytics.dim_date.year": "Year.",
    "analytics.dim_date.season": "Northern-hemisphere meteorological season.",
    "analytics.dim_site.site_key": "Surrogate key.",
    "analytics.dim_site.site_id": "Eagle or Mouse for the MVP subset.",
    "analytics.dim_site.timezone": "IANA timezone for the site.",
    "analytics.dim_building.building_key": "Surrogate key.",
    "analytics.dim_building.building_id": "Building identifier.",
    "analytics.dim_building.site_id": "Site identifier.",
    "analytics.dim_building.primaryspaceusage": "Primary use. Null is not replaced.",
    "analytics.dim_building.sub_primaryspaceusage": "Sub-use.",
    "analytics.dim_building.sqm": "Floor area in square meters.",
    "analytics.dim_building.sqft": "Floor area in square feet.",
    "analytics.dim_building.timezone": "IANA timezone.",
    "analytics.dim_building.yearbuilt": "Year built.",
    "analytics.dim_weather.weather_key": "Surrogate key.",
    "analytics.dim_weather.site_id": "Site identifier.",
    "analytics.dim_weather.timestamp_local": "Local hour.",
    "analytics.dim_weather.air_temperature": "Air temperature with out-of-range values stored null.",
    "analytics.dim_weather.cloud_coverage": "Cloud code. 9 and values outside 0-8 are stored null.",
    "analytics.dim_weather.dew_temperature": "Dew point, unchanged.",
    "analytics.dim_weather.precip_depth_1hr": "One-hour precipitation. Negative values, including -1, are stored null.",
    "analytics.dim_weather.precip_depth_6hr": "Six-hour precipitation. Negative values, including -1, are stored null.",
    "analytics.dim_weather.sea_level_pressure": "Sea-level pressure, unchanged.",
    "analytics.dim_weather.wind_direction": "Wind direction. Values outside 0-360 are stored null.",
    "analytics.dim_weather.wind_speed": "Wind speed. Negative values are stored null.",
    "analytics.fact_electricity.fact_id": "Surrogate key.",
    "analytics.fact_electricity.building_key": "FK to dim_building.",
    "analytics.fact_electricity.site_key": "FK to dim_site.",
    "analytics.fact_electricity.date_key": "FK to dim_date.",
    "analytics.fact_electricity.weather_key": "FK to dim_weather. Null when that site-hour has no weather row.",
    "analytics.fact_electricity.building_id": "Building identifier.",
    "analytics.fact_electricity.site_id": "Site identifier.",
    "analytics.fact_electricity.timestamp_local": "Local hour.",
    "analytics.fact_electricity.reading_value": "kWh as published. Null when the source cell was blank.",
    "analytics.fact_electricity.is_missing": "True when the source cell was blank.",
    "analytics.fact_electricity.anomaly_iqr": "IQR flag copied from staging.",
    "analytics.fact_electricity.anomaly_z": "Robust z-score flag copied from staging.",
    "analytics.fact_electricity.unit": "Published unit label, kWh.",
    "analytics.fact_electricity.run_id": "pipeline_run that published the row.",
    "dq.pipeline_run.run_id": "Surrogate key for one pipeline execution.",
    "dq.pipeline_run.started_at": "Start time.",
    "dq.pipeline_run.finished_at": "Finish time.",
    "dq.pipeline_run.status": "running, success, or failed.",
    "dq.pipeline_run.git_sha": "Git HEAD when the run started. Null when there is no commit.",
    "dq.pipeline_run.subset_file": "Allow-list path and sha256.",
    "dq.pipeline_run.rows_raw": "JSON object of raw table row counts.",
    "dq.pipeline_run.rows_staging": "JSON object of staging table row counts.",
    "dq.pipeline_run.rows_quarantine": "Rows inserted into dq.quarantine for this run.",
    "dq.pipeline_run.rows_fact": "Rows in analytics.fact_electricity after publish.",
    "dq.pipeline_run.rules_executed": "Distinct rule ids executed.",
    "dq.pipeline_run.run_score": "Post-clean run score, a row-weighted average of table scores, from 0 to 1.",
    "dq.pipeline_run.duration_seconds": "Wall time for the run.",
    "dq.pipeline_run.error_message": "Exception text when status is failed.",
    "dq.rule_result.result_id": "Surrogate key.",
    "dq.rule_result.run_id": "FK to pipeline_run.",
    "dq.rule_result.rule_id": "Rule id such as C2 or V6.",
    "dq.rule_result.rule_name": "Short rule name.",
    "dq.rule_result.dimension": "completeness, validity, uniqueness, consistency, or anomaly.",
    "dq.rule_result.table_name": "Logical table the rule scores.",
    "dq.rule_result.column_name": "Column the rule scores.",
    "dq.rule_result.severity": "critical, high, medium, or low.",
    "dq.rule_result.weight": "4, 3, 2, or 1, matching severity.",
    "dq.rule_result.stage": "pre is before quarantine removal and weather-sentinel nulling. post is after.",
    "dq.rule_result.tested_count": "Rows the rule evaluated.",
    "dq.rule_result.failed_count": "Rows that failed.",
    "dq.rule_result.pass_rate": "1 - failed/tested. Null when tested_count is 0, and then the rule is left out of the score.",
    "dq.rule_result.disposition": "What happens to a failing record.",
    "dq.quarantine.quarantine_id": "Surrogate key.",
    "dq.quarantine.run_id": "FK to pipeline_run.",
    "dq.quarantine.rule_id": "Rule that logged the row.",
    "dq.quarantine.severity": "Severity copied from the rule.",
    "dq.quarantine.table_name": "meter_reading_long, building, or weather.",
    "dq.quarantine.building_id": "Building, when the failure is at building grain.",
    "dq.quarantine.site_id": "Site, when known.",
    "dq.quarantine.timestamp_local": "Hour, when the failure is at hour grain. Null for a whole-building failure.",
    "dq.quarantine.column_name": "Column that failed.",
    "dq.quarantine.original_value": "Value before a sentinel was nulled in analytics.",
    "dq.quarantine.detail": "Short reason.",
    "dq.column_score.run_id": "FK to pipeline_run.",
    "dq.column_score.stage": "pre or post.",
    "dq.column_score.table_name": "Logical table.",
    "dq.column_score.column_name": "Column.",
    "dq.column_score.score": "Weighted average of pass rates for rules on this column.",
    "dq.column_score.rule_count": "Rules included in the average.",
    "dq.table_score.run_id": "FK to pipeline_run.",
    "dq.table_score.stage": "pre or post.",
    "dq.table_score.table_name": "Logical table.",
    "dq.table_score.score": "Weighted average of pass rates for rules on this table.",
    "dq.table_score.row_weight": "Staging row count used to weight this table in the run score.",
}


def main() -> None:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT table_schema, table_name, column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema IN ('staging', 'analytics', 'dq')
                  AND table_name NOT LIKE 'v_%'
                ORDER BY table_schema, table_name, ordinal_position
                """
            )
            columns = cur.fetchall()
    lines = [
        "# Data dictionary",
        "",
        "One row per column in staging, analytics, and dq. Raw tables are text mirrors of the CSV files plus load_id, source_file, and source_row_number.",
        "The electricity unit is the published kWh label. This dictionary does not re-derive it.",
        "",
        "| table | column | type | nullable | description | source / transform |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    missing = []
    for column in columns:
        key = f"{column['table_schema']}.{column['table_name']}.{column['column_name']}"
        description = DESCRIPTIONS.get(key, f"{column['column_name']} on {column['table_schema']}.{column['table_name']}.")
        lines.append(
            f"| {column['table_schema']}.{column['table_name']} | {column['column_name']} | {column['data_type']} | {column['is_nullable']} | {description} | see description |"
        )
    lines.append("")
    path = ROOT / "docs" / "data_dictionary.md"
    path.write_text("\n".join(lines) + "\n")
    print(f"wrote {path} ({len(columns)} columns)")


if __name__ == "__main__":
    main()
