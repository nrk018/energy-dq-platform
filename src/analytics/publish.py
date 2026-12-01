"""Publish the star schema from staging, excluding critical and high meter quarantines."""


def publish(conn, run_id: int, allow: list[str]) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            TRUNCATE
              analytics.fact_electricity,
              analytics.dim_weather,
              analytics.dim_building,
              analytics.dim_site,
              analytics.dim_date
            RESTART IDENTITY
            """
        )
        cur.execute(
            """
            INSERT INTO analytics.dim_date (
              date_key, timestamp_local, date, hour, dow, is_weekend, month, year, season
            )
            SELECT
              to_char(gs, 'YYYYMMDDHH24')::bigint,
              gs,
              gs::date,
              EXTRACT(HOUR FROM gs)::int,
              EXTRACT(DOW FROM gs)::int,
              EXTRACT(DOW FROM gs) IN (0, 6),
              EXTRACT(MONTH FROM gs)::int,
              EXTRACT(YEAR FROM gs)::int,
              CASE
                WHEN EXTRACT(MONTH FROM gs) IN (12, 1, 2) THEN 'winter'
                WHEN EXTRACT(MONTH FROM gs) IN (3, 4, 5) THEN 'spring'
                WHEN EXTRACT(MONTH FROM gs) IN (6, 7, 8) THEN 'summer'
                ELSE 'autumn'
              END
            FROM generate_series(
              timestamp '2016-01-01 00:00:00',
              timestamp '2017-12-31 23:00:00',
              interval '1 hour'
            ) AS gs
            """
        )
        cur.execute(
            """
            INSERT INTO analytics.dim_building (
              building_id, site_id, primaryspaceusage, sub_primaryspaceusage, sqm, sqft, timezone, yearbuilt
            )
            SELECT building_id, site_id, primaryspaceusage, sub_primaryspaceusage, sqm, sqft, timezone, yearbuilt
            FROM staging.building b
            WHERE b.building_id = ANY(%s)
              AND b.site_id IS NOT NULL
              AND NOT EXISTS (
                SELECT 1 FROM dq.quarantine q
                WHERE q.run_id = %s
                  AND q.severity IN ('critical', 'high')
                  AND q.table_name = 'building'
                  AND q.building_id = b.building_id
              )
            """,
            (allow, run_id),
        )
        cur.execute(
            """
            INSERT INTO analytics.dim_site (site_id, timezone)
            SELECT site_id, min(timezone)
            FROM analytics.dim_building
            GROUP BY site_id
            """
        )
        cur.execute(
            """
            INSERT INTO analytics.dim_weather (
              site_id, timestamp_local, air_temperature, cloud_coverage, dew_temperature,
              precip_depth_1hr, precip_depth_6hr, sea_level_pressure, wind_direction, wind_speed
            )
            SELECT site_id, timestamp_local,
              CASE WHEN air_temperature BETWEEN -80 AND 60 THEN air_temperature ELSE NULL END,
              CASE WHEN cloud_coverage BETWEEN 0 AND 8 THEN cloud_coverage ELSE NULL END,
              dew_temperature,
              CASE WHEN precip_depth_1hr >= 0 THEN precip_depth_1hr ELSE NULL END,
              CASE WHEN precip_depth_6hr >= 0 THEN precip_depth_6hr ELSE NULL END,
              sea_level_pressure,
              CASE WHEN wind_direction BETWEEN 0 AND 360 THEN wind_direction ELSE NULL END,
              CASE WHEN wind_speed >= 0 THEN wind_speed ELSE NULL END
            FROM (
              SELECT w.*,
                     row_number() OVER (
                       PARTITION BY site_id, timestamp_local ORDER BY source_row_number
                     ) AS rn
              FROM staging.weather w
              WHERE site_id IS NOT NULL AND timestamp_local IS NOT NULL
            ) ranked
            WHERE rn = 1
            """
        )
        cur.execute(
            """
            INSERT INTO analytics.fact_electricity (
              building_key, site_key, date_key, weather_key, building_id, site_id,
              timestamp_local, reading_value, is_missing, anomaly_iqr, anomaly_z, unit, run_id
            )
            SELECT b.building_key, s.site_key, d.date_key, w.weather_key,
                   m.building_id, m.site_id, m.timestamp_local, m.reading_value,
                   m.is_missing, m.anomaly_iqr, m.anomaly_z, m.unit, %s
            FROM staging.meter_reading_long m
            JOIN analytics.dim_building b ON b.building_id = m.building_id
            JOIN analytics.dim_site s ON s.site_id = m.site_id
            JOIN analytics.dim_date d ON d.timestamp_local = m.timestamp_local
            LEFT JOIN analytics.dim_weather w
              ON w.site_id = m.site_id AND w.timestamp_local = m.timestamp_local
            WHERE m.timestamp_local IS NOT NULL
              AND NOT EXISTS (
                SELECT 1 FROM dq.quarantine q
                WHERE q.run_id = %s
                  AND q.severity IN ('critical', 'high')
                  AND q.rule_id <> 'K2'
                  AND q.building_id IS NOT NULL
                  AND q.building_id = m.building_id
                  AND q.table_name IN ('meter_reading_long', 'building')
                  AND (q.timestamp_local IS NULL OR q.timestamp_local = m.timestamp_local)
              )
            """,
            (run_id, run_id),
        )
        cur.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS fact_building_ts
              ON analytics.fact_electricity (building_id, timestamp_local)
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS fact_building_date
              ON analytics.fact_electricity (building_key, date_key)
            """
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS fact_date ON analytics.fact_electricity (date_key)"
        )
        cur.execute("SELECT count(*) AS n FROM analytics.fact_electricity")
        fact_count = cur.fetchone()["n"]
    conn.commit()
    return fact_count
