"""Data-quality rules. Severity weights: critical 4, high 3, medium 2, low 1."""

from src.db import WEIGHTS
from src.dq.score import pass_rate


def _scalar(cur, query: str, params: dict) -> int:
    cur.execute(query, params)
    return int(cur.fetchone()["n"])


def _insert_result(cur, run_id: int, stage: str, rule: dict, tested: int, failed: int) -> None:
    rate = pass_rate(failed, tested)
    cur.execute(
        """
        INSERT INTO dq.rule_result (
          run_id, rule_id, rule_name, dimension, table_name, column_name,
          severity, weight, stage, tested_count, failed_count, pass_rate, disposition
        ) VALUES (
          %(run_id)s, %(rule_id)s, %(rule_name)s, %(dimension)s, %(table_name)s, %(column_name)s,
          %(severity)s, %(weight)s, %(stage)s, %(tested)s, %(failed)s, %(pass_rate)s, %(disposition)s
        )
        """,
        {
            "run_id": run_id,
            "stage": stage,
            "tested": tested,
            "failed": failed,
            "pass_rate": rate,
            "rule_id": rule["rule_id"],
            "rule_name": rule["rule_name"],
            "dimension": rule["dimension"],
            "table_name": rule["table_name"],
            "column_name": rule["column_name"],
            "severity": rule["severity"],
            "weight": rule["weight"],
            "disposition": rule["disposition"],
        },
    )


C1_TESTED = """
WITH bounds AS (
  SELECT building_id, min(timestamp_local) AS mn, max(timestamp_local) AS mx
  FROM {table}
  WHERE timestamp_local IS NOT NULL
  GROUP BY building_id
), expected AS (
  SELECT b.building_id, gs AS timestamp_local
  FROM bounds b
  CROSS JOIN LATERAL generate_series(b.mn, b.mx, interval '1 hour') gs
)
SELECT count(*) AS n FROM expected
"""

C1_FAILED = """
WITH bounds AS (
  SELECT building_id, min(timestamp_local) AS mn, max(timestamp_local) AS mx
  FROM {table}
  WHERE timestamp_local IS NOT NULL
  GROUP BY building_id
), expected AS (
  SELECT b.building_id, gs AS timestamp_local
  FROM bounds b
  CROSS JOIN LATERAL generate_series(b.mn, b.mx, interval '1 hour') gs
)
SELECT count(*) AS n
FROM expected e
WHERE NOT EXISTS (
  SELECT 1 FROM {table} m
  WHERE m.building_id = e.building_id AND m.timestamp_local = e.timestamp_local
)
"""

# Table names are fixed literals, not user input.
METER = "staging.meter_reading_long"
FACT = "analytics.fact_electricity"
BUILDING = "staging.building"
WEATHER = "staging.weather"
DIM_BUILDING = "analytics.dim_building"
DIM_WEATHER = "analytics.dim_weather"


def _rules(stage: str) -> list[dict]:
    meter = METER if stage == "pre" else FACT
    building = BUILDING if stage == "pre" else DIM_BUILDING
    weather = WEATHER if stage == "pre" else DIM_WEATHER
    rules = [
        _rule("C1", "Meter hour present", "completeness", "meter_reading_long", "timestamp_local", "medium",
              "Log the missing hour. Do not drop other rows.",
              C1_TESTED.format(table=meter), C1_FAILED.format(table=meter),
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, timestamp_local, column_name, detail)
                WITH bounds AS (
                  SELECT building_id, min(timestamp_local) AS mn, max(timestamp_local) AS mx
                  FROM staging.meter_reading_long WHERE timestamp_local IS NOT NULL GROUP BY building_id
                ), expected AS (
                  SELECT b.building_id, gs AS timestamp_local
                  FROM bounds b CROSS JOIN LATERAL generate_series(b.mn, b.mx, interval '1 hour') gs
                )
                SELECT %(run_id)s, 'C1', 'medium', 'meter_reading_long', e.building_id, e.timestamp_local, 'timestamp_local', 'missing hour'
                FROM expected e
                WHERE NOT EXISTS (
                  SELECT 1 FROM staging.meter_reading_long m
                  WHERE m.building_id = e.building_id AND m.timestamp_local = e.timestamp_local
                )
              """),
        _rule("C2", "Reading not null", "completeness", "meter_reading_long", "reading_value", "medium",
              "Flag is_missing. Do not quarantine.",
              f"SELECT count(*) AS n FROM {meter}",
              f"SELECT count(*) AS n FROM {meter} WHERE is_missing",
              None),
        _rule("C3", "Building attributes required", "completeness", "building", "sqm", "high",
              "Quarantine the building when building_id, site_id, or sqm is null.",
              f"SELECT count(*) AS n FROM {building}",
              f"SELECT count(*) AS n FROM {building} WHERE site_id IS NULL OR sqm IS NULL OR building_id IS NULL",
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, column_name, detail)
                SELECT %(run_id)s, 'C3', 'high', 'building', building_id, site_id, 'sqm', 'required attribute missing'
                FROM staging.building
                WHERE site_id IS NULL OR sqm IS NULL OR building_id IS NULL
              """),
        _rule("C4", "Weather hour present for site", "completeness", "weather", "timestamp_local", "medium",
              "Keep the meter row. Leave the weather key null and log the missing pair.",
              f"""
                SELECT count(*) AS n FROM (
                  SELECT DISTINCT site_id, timestamp_local FROM {meter}
                  WHERE site_id IS NOT NULL AND timestamp_local IS NOT NULL
                ) s
              """,
              f"""
                SELECT count(*) AS n FROM (
                  SELECT DISTINCT m.site_id, m.timestamp_local
                  FROM {meter} m
                  WHERE m.site_id IS NOT NULL AND m.timestamp_local IS NOT NULL
                    AND NOT EXISTS (
                      SELECT 1 FROM {weather} w
                      WHERE w.site_id = m.site_id AND w.timestamp_local = m.timestamp_local
                    )
                ) s
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, site_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'C4', 'medium', 'weather', m.site_id, m.timestamp_local, 'timestamp_local', 'no weather row'
                FROM (
                  SELECT DISTINCT site_id, timestamp_local FROM staging.meter_reading_long
                  WHERE site_id IS NOT NULL AND timestamp_local IS NOT NULL
                ) m
                WHERE NOT EXISTS (
                  SELECT 1 FROM staging.weather w
                  WHERE w.site_id = m.site_id AND w.timestamp_local = m.timestamp_local
                )
              """),
        _rule("C5", "Series ends at published end", "completeness", "meter_reading_long", "timestamp_local", "low",
              "Flag the run. Do not quarantine.",
              "SELECT 1 AS n",
              f"""
                SELECT CASE
                  WHEN max(timestamp_local) = timestamp '2017-12-31 23:00:00' THEN 0 ELSE 1
                END AS n FROM {meter}
              """,
              None),
        _rule("V1", "Timestamp parses", "validity", "meter_reading_long", "timestamp_local", "critical",
              "Quarantine the meter row.",
              f"SELECT count(*) AS n FROM {meter}",
              f"SELECT count(*) AS n FROM {meter} WHERE timestamp_local IS NULL",
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, column_name, original_value, detail)
                SELECT %(run_id)s, 'V1', 'critical', 'meter_reading_long', building_id, site_id, 'timestamp_local', reading_text, 'timestamp did not parse'
                FROM staging.meter_reading_long WHERE timestamp_local IS NULL
              """),
        _rule("V2", "Non-negative electricity", "validity", "meter_reading_long", "reading_value", "high",
              "Quarantine the meter row.",
              f"SELECT count(*) AS n FROM {meter} WHERE reading_value IS NOT NULL"
              if stage == "post" else
              f"SELECT count(*) AS n FROM {meter} WHERE reading_text IS NOT NULL",
              f"SELECT count(*) AS n FROM {meter} WHERE reading_value < 0"
              if stage == "post" else
              f"""
                SELECT count(*) AS n FROM {meter}
                WHERE (reading_value IS NOT NULL AND reading_value < 0)
                   OR (reading_text IS NOT NULL AND reading_value IS NULL)
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, timestamp_local, column_name, original_value, detail)
                SELECT %(run_id)s, 'V2', 'high', 'meter_reading_long', building_id, site_id, timestamp_local, 'reading_value', reading_text, 'negative or non-numeric'
                FROM staging.meter_reading_long
                WHERE (reading_value IS NOT NULL AND reading_value < 0)
                   OR (reading_text IS NOT NULL AND reading_value IS NULL)
              """),
        _rule("V3", "Hour on the hour", "validity", "meter_reading_long", "timestamp_local", "high",
              "Quarantine the meter row.",
              f"SELECT count(*) AS n FROM {meter} WHERE timestamp_local IS NOT NULL",
              f"""
                SELECT count(*) AS n FROM {meter}
                WHERE timestamp_local IS NOT NULL
                  AND (EXTRACT(MINUTE FROM timestamp_local) <> 0 OR EXTRACT(SECOND FROM timestamp_local) <> 0)
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'V3', 'high', 'meter_reading_long', building_id, site_id, timestamp_local, 'timestamp_local', 'not on the hour'
                FROM staging.meter_reading_long
                WHERE timestamp_local IS NOT NULL
                  AND (EXTRACT(MINUTE FROM timestamp_local) <> 0 OR EXTRACT(SECOND FROM timestamp_local) <> 0)
              """),
        _rule("V4", "Year in 2016 or 2017", "validity", "meter_reading_long", "timestamp_local", "critical",
              "Quarantine the meter row.",
              f"SELECT count(*) AS n FROM {meter} WHERE timestamp_local IS NOT NULL",
              f"""
                SELECT count(*) AS n FROM {meter}
                WHERE timestamp_local IS NOT NULL
                  AND EXTRACT(YEAR FROM timestamp_local) NOT IN (2016, 2017)
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'V4', 'critical', 'meter_reading_long', building_id, site_id, timestamp_local, 'timestamp_local', 'year outside 2016-2017'
                FROM staging.meter_reading_long
                WHERE timestamp_local IS NOT NULL AND EXTRACT(YEAR FROM timestamp_local) NOT IN (2016, 2017)
              """),
        _rule("V5", "Area positive", "validity", "building", "sqm", "high",
              "Quarantine the building.",
              f"SELECT count(*) AS n FROM {building} WHERE sqm IS NOT NULL",
              f"SELECT count(*) AS n FROM {building} WHERE sqm IS NOT NULL AND sqm <= 0",
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, column_name, original_value, detail)
                SELECT %(run_id)s, 'V5', 'high', 'building', building_id, site_id, 'sqm', sqm::text, 'sqm is not positive'
                FROM staging.building WHERE sqm IS NOT NULL AND sqm <= 0
              """),
        _rule("U1", "One building", "uniqueness", "building", "building_id", "critical",
              "Quarantine every copy when building_id is duplicated.",
              f"SELECT count(*) AS n FROM {building}",
              f"""
                SELECT count(*) AS n FROM {building} b
                WHERE building_id IN (
                  SELECT building_id FROM {building} GROUP BY building_id HAVING count(*) > 1
                )
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, column_name, detail)
                SELECT %(run_id)s, 'U1', 'critical', 'building', building_id, 'building_id', 'duplicate building_id'
                FROM staging.building
                WHERE building_id IN (
                  SELECT building_id FROM staging.building GROUP BY building_id HAVING count(*) > 1
                )
              """),
        _rule("U2", "One reading per building-hour", "uniqueness", "meter_reading_long", "timestamp_local", "critical",
              "Quarantine every copy of a duplicate building-hour.",
              f"SELECT count(*) AS n FROM {meter} WHERE timestamp_local IS NOT NULL",
              f"""
                SELECT count(*) AS n FROM {meter} m
                JOIN (
                  SELECT building_id, timestamp_local FROM {meter}
                  WHERE timestamp_local IS NOT NULL
                  GROUP BY 1, 2 HAVING count(*) > 1
                ) d USING (building_id, timestamp_local)
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, site_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'U2', 'critical', 'meter_reading_long', m.building_id, m.site_id, m.timestamp_local, 'timestamp_local', 'duplicate building-hour'
                FROM staging.meter_reading_long m
                JOIN (
                  SELECT building_id, timestamp_local FROM staging.meter_reading_long
                  WHERE timestamp_local IS NOT NULL GROUP BY 1, 2 HAVING count(*) > 1
                ) d USING (building_id, timestamp_local)
              """),
        _rule("U3", "One weather row per site-hour", "uniqueness", "weather", "timestamp_local", "high",
              "Keep the lowest source_row_number. Quarantine later copies. Real file has no duplicates.",
              f"SELECT count(*) AS n FROM {weather} WHERE timestamp_local IS NOT NULL",
              _u3_failed(stage),
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, site_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'U3', 'high', 'weather', site_id, timestamp_local, 'timestamp_local', 'duplicate site-hour'
                FROM (
                  SELECT site_id, timestamp_local,
                         row_number() OVER (PARTITION BY site_id, timestamp_local ORDER BY source_row_number) AS rn
                  FROM staging.weather
                  WHERE timestamp_local IS NOT NULL
                ) w WHERE rn > 1
              """),
        _rule("K1", "Meter building in metadata", "consistency", "meter_reading_long", "building_id", "critical",
              "Quarantine readings whose building_id is absent from metadata.",
              f"SELECT count(DISTINCT building_id) AS n FROM {meter}",
              f"""
                SELECT count(DISTINCT m.building_id) AS n
                FROM {meter} m
                WHERE NOT EXISTS (SELECT 1 FROM {BUILDING} b WHERE b.building_id = m.building_id)
              """,
              None if stage == "post" else """
                INSERT INTO dq.quarantine (run_id, rule_id, severity, table_name, building_id, timestamp_local, column_name, detail)
                SELECT %(run_id)s, 'K1', 'critical', 'meter_reading_long', m.building_id, m.timestamp_local, 'building_id', 'building_id not in metadata'
                FROM staging.meter_reading_long m
                WHERE NOT EXISTS (SELECT 1 FROM staging.building b WHERE b.building_id = m.building_id)
              """),
        _rule("K2", "Subset site has weather", "consistency", "weather", "site_id", "high",
              "Flag the site and keep the meter rows.",
              f"SELECT count(DISTINCT site_id) AS n FROM {meter} WHERE site_id IS NOT NULL",
              f"""
                SELECT count(*) AS n FROM (
                  SELECT DISTINCT m.site_id FROM {meter} m
                  WHERE m.site_id IS NOT NULL
                    AND NOT EXISTS (SELECT 1 FROM {weather} w WHERE w.site_id = m.site_id)
                ) s
              """,
              None),
        _rule("K3", "Presence flag matches file", "consistency", "building", "electricity_flag", "medium",
              "Flag the building. Token Yes means the electricity column exists. Do not drop readings.",
              f"SELECT count(*) AS n FROM {BUILDING}",
              f"""
                SELECT count(*) AS n FROM {BUILDING} b
                WHERE (b.electricity_flag = 'Yes') IS DISTINCT FROM (
                  EXISTS (
                    SELECT 1 FROM information_schema.columns c
                    WHERE c.table_schema = 'raw' AND c.table_name = 'electricity' AND c.column_name = b.building_id
                  )
                )
              """,
              None),
        _rule("K4", "Area unit agreement", "consistency", "building", "sqft", "medium",
              "Flag the building. Intensity uses sqm.",
              f"SELECT count(*) AS n FROM {building} WHERE sqm IS NOT NULL AND sqft IS NOT NULL AND sqm <> 0",
              f"""
                SELECT count(*) AS n FROM {building}
                WHERE sqm IS NOT NULL AND sqft IS NOT NULL AND sqm <> 0
                  AND (sqft / sqm < 10 OR sqft / sqm > 11)
              """,
              None),
    ]
    rules.extend(_v6_rules(stage))
    rules.extend(_anomaly_rules(stage, meter))
    return rules


def _u3_failed(stage: str) -> str:
    if stage == "pre":
        return """
            SELECT count(*) AS n FROM (
              SELECT row_number() OVER (PARTITION BY site_id, timestamp_local ORDER BY source_row_number) AS rn
              FROM staging.weather WHERE timestamp_local IS NOT NULL
            ) w WHERE rn > 1
        """
    return """
        SELECT count(*) AS n FROM (
          SELECT site_id, timestamp_local FROM analytics.dim_weather
          GROUP BY 1, 2 HAVING count(*) > 1
        ) d
    """


def _v6_rules(stage: str) -> list[dict]:
    table = "staging.weather" if stage == "pre" else "analytics.dim_weather"
    checks = [
        ("air_temperature", "air_temperature IS NOT NULL", "air_temperature < -80 OR air_temperature > 60"),
        ("cloud_coverage", "cloud_coverage IS NOT NULL", "cloud_coverage < 0 OR cloud_coverage > 9 OR cloud_coverage = 9"),
        ("wind_speed", "wind_speed IS NOT NULL", "wind_speed < 0"),
        ("wind_direction", "wind_direction IS NOT NULL", "wind_direction < 0 OR wind_direction > 360"),
        ("precip_depth_1hr", "precip_depth_1hr IS NOT NULL", "precip_depth_1hr < 0"),
        ("precip_depth_6hr", "precip_depth_6hr IS NOT NULL", "precip_depth_6hr < 0"),
    ]
    # Post-clean cloud 9 and precip -1 are stored as null, so they are not in the tested set.
    # Pre counts them as failures. Post failed counts must be 0 when cleaning worked.
    if stage == "post":
        checks[1] = ("cloud_coverage", "TRUE", "cloud_coverage IS NOT NULL AND (cloud_coverage < 0 OR cloud_coverage > 8)")
    rules = []
    for column, tested_pred, failed_pred in checks:
        quarantine = None
        if stage == "pre":
            quarantine = f"""
                INSERT INTO dq.quarantine (
                  run_id, rule_id, severity, table_name, site_id, timestamp_local, column_name, original_value, detail
                )
                SELECT %(run_id)s, 'V6', 'medium', 'weather', site_id, timestamp_local, '{column}', {column}::text,
                       'weather range or sentinel'
                FROM staging.weather WHERE {failed_pred}
            """
        rules.append(_rule(
            "V6", "Weather ranges", "validity", "weather", column, "medium",
            "Log the original value. Store null in analytics. Do not delete the weather row.",
            f"SELECT count(*) AS n FROM {table} WHERE {tested_pred}",
            f"SELECT count(*) AS n FROM {table} WHERE {failed_pred}",
            quarantine,
        ))
    return rules


def _anomaly_rules(stage: str, meter: str) -> list[dict]:
    return [
        _rule("A1", "IQR by building", "anomaly", "meter_reading_long", "reading_value", "medium",
              "Set anomaly_iqr and keep the row. Skip buildings with fewer than 24 non-null points or IQR 0.",
              f"""
                WITH stats AS (
                  SELECT building_id, count(reading_value) AS n,
                         percentile_cont(0.25) WITHIN GROUP (ORDER BY reading_value) AS q1,
                         percentile_cont(0.75) WITHIN GROUP (ORDER BY reading_value) AS q3
                  FROM {meter} WHERE reading_value IS NOT NULL GROUP BY building_id
                )
                SELECT count(*) AS n FROM {meter} m
                JOIN stats s USING (building_id)
                WHERE m.reading_value IS NOT NULL AND s.n >= 24 AND (s.q3 - s.q1) > 0
              """,
              f"SELECT count(*) AS n FROM {meter} WHERE anomaly_iqr",
              None),
        _rule("A2", "Robust z-score by building", "anomaly", "meter_reading_long", "reading_value", "medium",
              "Set anomaly_z and keep the row when MAD is positive.",
              f"""
                WITH stats AS (
                  SELECT building_id, percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value) AS med
                  FROM {meter} WHERE reading_value IS NOT NULL GROUP BY building_id
                ), mad AS (
                  SELECT m.building_id,
                         percentile_cont(0.5) WITHIN GROUP (ORDER BY abs(m.reading_value - s.med)) AS mad
                  FROM {meter} m JOIN stats s USING (building_id)
                  WHERE m.reading_value IS NOT NULL GROUP BY m.building_id
                )
                SELECT count(*) AS n FROM {meter} m
                JOIN mad ON mad.building_id = m.building_id
                WHERE m.reading_value IS NOT NULL AND mad.mad > 0
              """,
              f"SELECT count(*) AS n FROM {meter} WHERE anomaly_z",
              None),
    ]


def _rule(rule_id, name, dimension, table, column, severity, disposition, tested, failed, quarantine):
    return {
        "rule_id": rule_id,
        "rule_name": name,
        "dimension": dimension,
        "table_name": table,
        "column_name": column,
        "severity": severity,
        "weight": WEIGHTS[severity],
        "disposition": disposition,
        "tested_sql": tested,
        "failed_sql": failed,
        "quarantine_sql": quarantine,
    }


def run_rules(conn, run_id: int, stage: str) -> list[str]:
    rules = _rules(stage)
    with conn.cursor() as cur:
        for rule in rules:
            tested = _scalar(cur, rule["tested_sql"], {"run_id": run_id})
            failed = _scalar(cur, rule["failed_sql"], {"run_id": run_id})
            if failed > tested:
                failed = tested
            _insert_result(cur, run_id, stage, rule, tested, failed)
            if rule["quarantine_sql"]:
                cur.execute(rule["quarantine_sql"], {"run_id": run_id})
        cur.execute(
            "SELECT failed_count AS n FROM dq.rule_result WHERE run_id = %s AND stage = 'pre' AND rule_id = 'U1'",
            (run_id,),
        )
        row = cur.fetchone()
    conn.commit()
    if stage == "pre" and row and row["n"] > 0:
        raise RuntimeError("U1 found duplicate building_id values. Resolve metadata before publish.")
    return sorted({rule["rule_id"] for rule in rules})
