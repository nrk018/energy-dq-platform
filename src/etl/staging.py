"""Unpivot the allow-list and flag anomalies. Nulls stay as rows."""

from src.db import qident


def _allow_columns(cur, allow: list[str]) -> list[str]:
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'raw' AND table_name = 'electricity'
        """
    )
    present = {row["column_name"] for row in cur.fetchall()}
    missing = [name for name in allow if name not in present]
    if missing:
        raise ValueError(f"allow-list ids not in raw.electricity: {missing[:5]}")
    return allow


def build_staging(conn, load_id: int, allow: list[str]) -> dict[str, int]:
    with conn.cursor() as cur:
        cur.execute(
            """
            TRUNCATE
              staging.meter_reading_long,
              staging.building,
              staging.weather
            RESTART IDENTITY
            """
        )
        cur.execute(
            """
            INSERT INTO staging.building (
              building_id, site_id, primaryspaceusage, sub_primaryspaceusage,
              sqm, sqft, timezone, electricity_flag, yearbuilt, load_id
            )
            SELECT
              building_id,
              NULLIF(site_id, ''),
              NULLIF(primaryspaceusage, ''),
              NULLIF(sub_primaryspaceusage, ''),
              CASE WHEN sqm ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN sqm::numeric ELSE NULL END,
              CASE WHEN sqft ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN sqft::numeric ELSE NULL END,
              NULLIF(timezone, ''),
              NULLIF(electricity, ''),
              CASE WHEN yearbuilt ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN yearbuilt::numeric ELSE NULL END,
              %s
            FROM raw.metadata
            """,
            (load_id,),
        )
        cur.execute(
            """
            INSERT INTO staging.weather (
              site_id, timestamp_local, air_temperature, cloud_coverage, dew_temperature,
              precip_depth_1hr, precip_depth_6hr, sea_level_pressure, wind_direction,
              wind_speed, source_row_number, load_id
            )
            SELECT
              NULLIF(site_id, ''),
              CASE
                WHEN "timestamp" ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$'
                THEN "timestamp"::timestamp ELSE NULL
              END,
              CASE WHEN "airTemperature" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "airTemperature"::numeric ELSE NULL END,
              CASE WHEN "cloudCoverage" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "cloudCoverage"::numeric ELSE NULL END,
              CASE WHEN "dewTemperature" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "dewTemperature"::numeric ELSE NULL END,
              CASE WHEN "precipDepth1HR" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "precipDepth1HR"::numeric ELSE NULL END,
              CASE WHEN "precipDepth6HR" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "precipDepth6HR"::numeric ELSE NULL END,
              CASE WHEN "seaLvlPressure" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "seaLvlPressure"::numeric ELSE NULL END,
              CASE WHEN "windDirection" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "windDirection"::numeric ELSE NULL END,
              CASE WHEN "windSpeed" ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN "windSpeed"::numeric ELSE NULL END,
              source_row_number,
              %s
            FROM raw.weather
            """,
            (load_id,),
        )
        columns = _allow_columns(cur, allow)
        values_sql = ", ".join(f"('{name}', {qident(name)})" for name in columns)
        cur.execute(
            f"""
            INSERT INTO staging.meter_reading_long (
              building_id, site_id, timestamp_local, reading_text, reading_value,
              is_missing, unit, load_id
            )
            SELECT
              v.building_id,
              b.site_id,
              CASE
                WHEN e."timestamp" ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}} [0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}$'
                THEN e."timestamp"::timestamp ELSE NULL
              END,
              NULLIF(v.reading_text, ''),
              CASE
                WHEN NULLIF(v.reading_text, '') IS NULL THEN NULL
                WHEN v.reading_text ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN v.reading_text::numeric
                ELSE NULL
              END,
              (NULLIF(v.reading_text, '') IS NULL),
              'kWh',
              %s
            FROM raw.electricity e
            CROSS JOIN LATERAL (VALUES {values_sql}) AS v(building_id, reading_text)
            LEFT JOIN staging.building b ON b.building_id = v.building_id
            """,
            (load_id,),
        )
        counts = {}
        for table in ("building", "weather", "meter_reading_long"):
            cur.execute(f"SELECT count(*) AS n FROM staging.{table}")
            counts[table] = cur.fetchone()["n"]
    conn.commit()
    return counts


def flag_anomalies(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            WITH stats AS (
              SELECT building_id,
                     count(reading_value) AS n,
                     percentile_cont(0.25) WITHIN GROUP (ORDER BY reading_value) AS q1,
                     percentile_cont(0.75) WITHIN GROUP (ORDER BY reading_value) AS q3,
                     percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value) AS med
              FROM staging.meter_reading_long
              WHERE reading_value IS NOT NULL
              GROUP BY building_id
            ),
            mad AS (
              SELECT m.building_id,
                     percentile_cont(0.5) WITHIN GROUP (ORDER BY abs(m.reading_value - s.med)) AS mad
              FROM staging.meter_reading_long m
              JOIN stats s USING (building_id)
              WHERE m.reading_value IS NOT NULL
              GROUP BY m.building_id
            )
            UPDATE staging.meter_reading_long m
            SET anomaly_iqr = CASE
                  WHEN s.n >= 24 AND (s.q3 - s.q1) > 0
                       AND (m.reading_value < s.q1 - 1.5 * (s.q3 - s.q1)
                         OR m.reading_value > s.q3 + 1.5 * (s.q3 - s.q1))
                  THEN true ELSE false END,
                anomaly_z = CASE
                  WHEN mad.mad > 0
                       AND abs(m.reading_value - s.med) / (1.4826 * mad.mad) > 3
                  THEN true ELSE false END
            FROM stats s
            JOIN mad ON mad.building_id = s.building_id
            WHERE m.building_id = s.building_id
              AND m.reading_value IS NOT NULL
            """
        )
    conn.commit()
