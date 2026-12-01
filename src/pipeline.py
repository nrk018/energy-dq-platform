"""Load the Eagle and Mouse electricity extract, score it, and publish the star schema."""

import argparse
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pandas as pd
import psycopg
from psycopg.types.json import Json

from src.db import ROOT, SQL_DIR, connect, ensure_database, execute_script, reset_data_schemas
from src.insights import write_insights
from src.rules import load_rules, run_rules
from src.score import summarize

SAFE_ID = re.compile(r"[A-Za-z0-9_]+")
NUMBER = r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$"
TIMESTAMP_PATTERN = r"^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$"
ALLOW_LIST = ROOT / "data" / "subset" / "electricity_buildings.txt"
EXCLUDED_RULES = ("V1", "V2", "V3", "V4", "V5", "C3", "U2", "K1")

RAW_BUILDING_COLUMNS = [
    "building_id",
    "site_id",
    "building_id_kaggle",
    "site_id_kaggle",
    "primaryspaceusage",
    "sub_primaryspaceusage",
    "sqm",
    "sqft",
    "lat",
    "lng",
    "timezone",
    "electricity",
    "hotwater",
    "chilledwater",
    "steam",
    "water",
    "irrigation",
    "solar",
    "gas",
    "industry",
    "subindustry",
    "heatingtype",
    "yearbuilt",
    "date_opened",
    "numberoffloors",
    "occupants",
    "energystarscore",
    "eui",
    "site_eui",
    "source_eui",
    "leed_level",
    "rating",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the energy data-quality pipeline")
    parser.add_argument(
        "--data-dir",
        default=os.environ.get("BDG2_DATA_DIR", str(Path.home() / ".cache" / "bdg2-inspect")),
        help="Directory with metadata.csv, weather.csv, and electricity.csv, or a BDG2 clone",
    )
    parser.add_argument("--subset", default=str(ALLOW_LIST))
    args = parser.parse_args()
    started = time.perf_counter()
    paths = resolve_inputs(Path(args.data_dir))
    allow = read_allow_list(Path(args.subset))
    ensure_database()
    with connect() as conn:
        execute_script(conn, SQL_DIR / "ddl" / "01_schemas.sql")
        execute_script(conn, SQL_DIR / "ddl" / "02_dq.sql")
        run_id = start_run(conn, args.subset)
        conn.commit()
        try:
            conn.execute("SET work_mem = '128MB'")
            reset_data_schemas(conn)
            rows_raw = load_raw(conn, paths, allow, run_id)
            rows_staging = build_staging(conn, allow)
            execute_script(conn, SQL_DIR / "dq" / "anomalies.sql")
            pre_inserted = run_rules(conn, run_id, "pre")
            execute_script(conn, SQL_DIR / "dq" / "quarantine.sql", {"run_id": run_id})
            execute_script(conn, SQL_DIR / "analytics" / "load.sql", {"run_id": run_id})
            post_inserted = run_rules(conn, run_id, "post")
            scores = store_scores(conn, run_id)
            rows_quarantine = scalar(conn, "SELECT count(*) FROM dq.quarantine WHERE run_id = %s", (run_id,))
            rows_fact = scalar(conn, "SELECT count(*) FROM analytics.fact_electricity")
            duration = time.perf_counter() - started
            finish_run(
                conn,
                run_id,
                rows_raw,
                rows_staging,
                rows_quarantine,
                rows_fact,
                distinct_rules(),
                scores,
                duration,
            )
            conn.commit()
            summary = {
                "run_id": run_id,
                "status": "success",
                "git_sha": git_sha(),
                "subset_file": str(args.subset),
                "rows_raw": rows_raw,
                "rows_staging": rows_staging,
                "rows_quarantine": rows_quarantine,
                "rows_fact": rows_fact,
                "rules_executed": distinct_rules(),
                "rule_rows_pre": pre_inserted,
                "rule_rows_post": post_inserted,
                "run_score": scores["pre"],
                "post_run_score": scores["post"],
                "duration_seconds": round(duration, 3),
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
            write_run_log(summary)
            write_metrics(conn, summary)
            write_insights(conn, ROOT / "docs" / "insights.md")
            print(json.dumps(summary, indent=2, default=json_default))
        except Exception as exc:
            conn.rollback()
            with connect() as err_conn:
                err_conn.execute(
                    """
                    UPDATE dq.pipeline_run
                    SET status = 'failed', finished_at = now(), error_message = %s,
                        duration_seconds = %s
                    WHERE run_id = %s
                    """,
                    (str(exc), round(time.perf_counter() - started, 3), run_id),
                )
                err_conn.commit()
            failed = {
                "run_id": run_id,
                "status": "failed",
                "error_message": str(exc),
                "duration_seconds": round(time.perf_counter() - started, 3),
            }
            write_run_log(failed)
            raise


def resolve_inputs(data_dir: Path) -> dict[str, Path]:
    layouts = [
        {
            "metadata": data_dir / "metadata.csv",
            "weather": data_dir / "weather.csv",
            "electricity": data_dir / "electricity.csv",
        },
        {
            "metadata": data_dir / "data" / "metadata" / "metadata.csv",
            "weather": data_dir / "data" / "weather" / "weather.csv",
            "electricity": data_dir / "data" / "meters" / "raw" / "electricity.csv",
        },
    ]
    for layout in layouts:
        if all(path.exists() for path in layout.values()):
            return layout
    missing = ", ".join(str(path) for path in layouts[0].values())
    raise SystemExit(f"Could not find metadata.csv, weather.csv, and electricity.csv under {data_dir}. Tried {missing}")


def read_allow_list(path: Path) -> list[str]:
    ids = [line.strip() for line in path.read_text().splitlines() if line.strip()]
    bad = [building_id for building_id in ids if not SAFE_ID.fullmatch(building_id)]
    if bad:
        raise SystemExit(f"Unsafe building id in {path}: {bad[0]}")
    off_subset = [
        building_id
        for building_id in ids
        if not (building_id.startswith("Eagle_") or building_id.startswith("Mouse_"))
    ]
    if off_subset:
        raise SystemExit(f"{path} includes a building outside Eagle and Mouse: {off_subset[0]}")
    if len(ids) != len(set(ids)):
        raise SystemExit(f"{path} contains duplicate building ids")
    return ids


def load_raw(conn, paths: dict[str, Path], allow: list[str], run_id: int) -> dict:
    meta = pd.read_csv(paths["metadata"], dtype=str, keep_default_na=False)
    weather = pd.read_csv(paths["weather"], dtype=str, keep_default_na=False)
    missing = [column for column in RAW_BUILDING_COLUMNS if column not in meta.columns]
    if missing:
        raise SystemExit(f"metadata.csv is missing columns: {missing}")
    copy_frame(
        conn,
        "raw.building",
        ["load_id", "source_file", "source_row_number", *RAW_BUILDING_COLUMNS],
        (
            [run_id, "metadata.csv", index + 1, *[row[column] for column in RAW_BUILDING_COLUMNS]]
            for index, row in meta.iterrows()
        ),
    )
    weather_columns = [
        "timestamp",
        "site_id",
        "airTemperature",
        "cloudCoverage",
        "dewTemperature",
        "precipDepth1HR",
        "precipDepth6HR",
        "seaLvlPressure",
        "windDirection",
        "windSpeed",
    ]
    missing_weather = [column for column in weather_columns if column not in weather.columns]
    if missing_weather:
        raise SystemExit(f"weather.csv is missing columns: {missing_weather}")
    copy_frame(
        conn,
        "raw.weather",
        [
            "load_id",
            "source_file",
            "source_row_number",
            "timestamp_text",
            "site_id",
            "airtemperature",
            "cloudcoverage",
            "dewtemperature",
            "precipdepth1hr",
            "precipdepth6hr",
            "sealevelpressure",
            "winddirection",
            "windspeed",
        ],
        (
            [run_id, "weather.csv", index + 1, *[row[column] for column in weather_columns]]
            for index, row in weather.iterrows()
        ),
    )
    electricity_rows, meter_columns = load_electricity(conn, paths["electricity"], allow, run_id)
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO raw.meter_column (building_id) VALUES (%s)",
            [(value,) for value in meter_columns],
        )
    return {
        "building": int(len(meta)),
        "weather": int(len(weather)),
        "electricity": electricity_rows,
        "meter_columns": len(meter_columns),
    }


def load_electricity(conn, path: Path, allow: list[str], run_id: int) -> tuple[int, list[str]]:
    import csv

    with path.open(newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if header[0] != "timestamp":
            raise SystemExit(f"electricity.csv first column is {header[0]!r}, expected timestamp")
        index = {name: position for position, name in enumerate(header)}
        missing = [building_id for building_id in allow if building_id not in index]
        if missing:
            raise SystemExit(f"{len(missing)} allow-list buildings are not electricity columns, first {missing[0]}")
        meter_columns = header[1:]
        column_sql = ", ".join(f'"{building_id}" text' for building_id in allow)
        conn.execute(
            f"""
            CREATE TABLE raw.electricity (
              load_id bigint NOT NULL,
              source_file text NOT NULL,
              source_row_number bigint NOT NULL,
              timestamp_text text,
              {column_sql}
            )
            """
        )
        copy_columns = sql_ident_list(["load_id", "source_file", "source_row_number", "timestamp_text", *allow])
        loaded = 0
        with conn.cursor() as cur:
            with cur.copy(f"COPY raw.electricity ({copy_columns}) FROM STDIN") as copy:
                for row in reader:
                    loaded += 1
                    values = [run_id, "electricity.csv", loaded, row[0]]
                    for building_id in allow:
                        cell = row[index[building_id]] if index[building_id] < len(row) else ""
                        values.append(cell if cell != "" else None)
                    copy.write_row(values)
                    if loaded % 5000 == 0:
                        print(f"electricity rows copied: {loaded}", flush=True)
    return loaded, meter_columns


def copy_frame(conn, table: str, columns: list[str], rows) -> None:
    column_list = ", ".join(columns)
    with conn.cursor() as cur:
        with cur.copy(f"COPY {table} ({column_list}) FROM STDIN") as copy:
            for row in rows:
                copy.write_row([None if value == "" else value for value in row])


def sql_ident_list(names: list[str]) -> str:
    rendered = []
    for name in names:
        if name in {"load_id", "source_file", "source_row_number", "timestamp_text"}:
            rendered.append(name)
        else:
            rendered.append(f'"{name}"')
    return ", ".join(rendered)


def build_staging(conn, allow: list[str]) -> dict:
    conn.execute(
        """
        INSERT INTO staging.building (
          building_id, site_id, primaryspaceusage, sub_primaryspaceusage, sqm, sqft,
          lat, lng, timezone, electricity_flag, industry, yearbuilt, source_row_number
        )
        SELECT DISTINCT ON (building_id)
          building_id,
          nullif(btrim(site_id), ''),
          nullif(btrim(primaryspaceusage), ''),
          nullif(btrim(sub_primaryspaceusage), ''),
          staging.to_num(sqm),
          staging.to_num(sqft),
          staging.to_num(lat),
          staging.to_num(lng),
          nullif(btrim(timezone), ''),
          nullif(btrim(electricity), ''),
          nullif(btrim(industry), ''),
          staging.to_num(yearbuilt),
          source_row_number
        FROM raw.building
        WHERE nullif(btrim(building_id), '') IS NOT NULL
        ORDER BY building_id, source_row_number
        """
    )
    conn.execute(
        """
        INSERT INTO staging.weather (
          site_id, timestamp_local, air_temperature, cloud_coverage, dew_temperature,
          precip_depth_1hr, precip_depth_6hr, sea_lvl_pressure, wind_direction, wind_speed
        )
        SELECT DISTINCT ON (site_id, timestamp_text)
          site_id,
          timestamp_text::timestamp,
          staging.to_num(airtemperature),
          staging.to_num(cloudcoverage),
          staging.to_num(dewtemperature),
          staging.to_num(precipdepth1hr),
          staging.to_num(precipdepth6hr),
          staging.to_num(sealevelpressure),
          staging.to_num(winddirection),
          staging.to_num(windspeed)
        FROM raw.weather
        WHERE site_id IN (
          SELECT DISTINCT site_id
          FROM staging.building
          WHERE building_id = ANY(%s)
        )
          AND timestamp_text ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$'
        ORDER BY site_id, timestamp_text, source_row_number
        """,
        (allow,),
    )
    values = ",\n".join(
        f"('{building_id}', e.\"{building_id}\")" for building_id in allow
    )
    conn.execute(
        f"""
        INSERT INTO staging.meter_reading_long (
          building_id, site_id, timestamp_local, reading_value, is_missing, invalid_reading, unit
        )
        SELECT
          u.building_id,
          b.site_id,
          e.timestamp_text::timestamp,
          CASE
            WHEN btrim(coalesce(u.reading_text, '')) ~ '{NUMBER}'
              THEN btrim(u.reading_text)::numeric
          END,
          nullif(btrim(coalesce(u.reading_text, '')), '') IS NULL,
          nullif(btrim(coalesce(u.reading_text, '')), '') IS NOT NULL
            AND btrim(u.reading_text) !~ '{NUMBER}',
          'kWh'
        FROM (
          SELECT DISTINCT ON (timestamp_text) *
          FROM raw.electricity
          WHERE timestamp_text ~ '{TIMESTAMP_PATTERN}'
          ORDER BY timestamp_text, source_row_number
        ) e
        CROSS JOIN LATERAL (
          VALUES
            {values}
        ) AS u(building_id, reading_text)
        LEFT JOIN staging.building b ON b.building_id = u.building_id
        """
    )
    counts = {
        "building": scalar(conn, "SELECT count(*) FROM staging.building"),
        "weather": scalar(conn, "SELECT count(*) FROM staging.weather"),
        "meter_reading_long": scalar(conn, "SELECT count(*) FROM staging.meter_reading_long"),
    }
    expected_long = len(allow) * scalar(conn, "SELECT count(*) FROM raw.electricity")
    if counts["meter_reading_long"] != expected_long:
        raise SystemExit(
            f"long meter rows {counts['meter_reading_long']} != {len(allow)} buildings x electricity hours {expected_long}"
        )
    return counts


def store_scores(conn, run_id: int) -> dict[str, str | None]:
    stored = {}
    for stage in ("pre", "post"):
        results = fetch_results(conn, run_id, stage)
        weights = table_weights(conn, stage)
        summary = summarize(results, weights)
        with conn.cursor() as cur:
            for row in summary["columns"]:
                cur.execute(
                    """
                    INSERT INTO dq.column_score (run_id, stage, table_name, column_name, score)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (run_id, stage, row["table"], row["column"], row["score"]),
                )
            for row in summary["tables"]:
                cur.execute(
                    """
                    INSERT INTO dq.table_score (run_id, stage, table_name, score, row_count)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (run_id, stage, row["table"], row["score"], row["row_count"]),
                )
        stored[stage] = None if summary["run_score"] is None else format(summary["run_score"], "f")
    return stored


def fetch_results(conn, run_id: int, stage: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT table_name AS table, column_name AS column, severity,
               tested_count AS tested, failed_count AS failed
        FROM dq.rule_result
        WHERE run_id = %s AND stage = %s
        """,
        (run_id, stage),
    ).fetchall()
    return [
        {
            "table": row[0],
            "column": row[1],
            "severity": row[2],
            "tested": row[3],
            "failed": row[4],
        }
        for row in rows
    ]


def table_weights(conn, stage: str) -> dict[str, int]:
    weights = {
        "staging.meter_reading_long": scalar(conn, "SELECT count(*) FROM staging.meter_reading_long"),
        "staging.building": scalar(conn, "SELECT count(*) FROM staging.building"),
        "staging.weather": scalar(conn, "SELECT count(*) FROM staging.weather"),
        "raw.building": scalar(conn, "SELECT count(*) FROM raw.building"),
        "raw.electricity": scalar(conn, "SELECT count(*) FROM raw.electricity"),
        "raw.weather": scalar(conn, "SELECT count(*) FROM raw.weather"),
        "analytics.v_meter": scalar(conn, "SELECT count(*) FROM analytics.fact_electricity"),
        "analytics.weather_hour": scalar(conn, "SELECT count(*) FROM analytics.weather_hour"),
    }
    if stage == "pre":
        weights["analytics.v_meter"] = weights["staging.meter_reading_long"]
        weights["analytics.weather_hour"] = weights["staging.weather"]
    return weights


def start_run(conn, subset_file: str) -> int:
    row = conn.execute(
        """
        INSERT INTO dq.pipeline_run (status, git_sha, subset_file)
        VALUES ('running', %s, %s)
        RETURNING run_id
        """,
        (git_sha(), subset_file),
    ).fetchone()
    return int(row[0])


def finish_run(conn, run_id, rows_raw, rows_staging, rows_quarantine, rows_fact, rules_executed, scores, duration) -> None:
    conn.execute(
        """
        UPDATE dq.pipeline_run
        SET status = 'success',
            finished_at = now(),
            rows_raw = %s,
            rows_staging = %s,
            rows_quarantine = %s,
            rows_fact = %s,
            rules_executed = %s,
            run_score = %s,
            post_run_score = %s,
            duration_seconds = %s
        WHERE run_id = %s
        """,
        (
            Json(rows_raw),
            Json(rows_staging),
            rows_quarantine,
            rows_fact,
            rules_executed,
            scores["pre"],
            scores["post"],
            round(duration, 3),
            run_id,
        ),
    )


def distinct_rules() -> int:
    return len({rule["id"] for rule in load_rules()})


def scalar(conn, statement: str, params=None) -> int:
    row = conn.execute(statement, params).fetchone()
    return int(row[0])


def git_sha() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def write_run_log(summary: dict) -> None:
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    (log_dir / f"run_{summary['run_id']}.json").write_text(
        json.dumps(summary, indent=2, default=json_default) + "\n"
    )


def write_metrics(conn, summary: dict) -> None:
    path = ROOT / "docs" / "build_metrics.md"
    lines = [
        f"## Run {summary['run_id']}",
        "",
        "Counts below were read from PostgreSQL after this run.",
        "",
        f"- Status: {summary['status']}",
        f"- Duration seconds: {summary['duration_seconds']}",
        f"- Distinct rule ids: {summary['rules_executed']}",
        f"- Raw rows: `{json.dumps(summary['rows_raw'])}`",
        f"- Staging rows: `{json.dumps(summary['rows_staging'])}`",
        f"- Quarantine rows: {summary['rows_quarantine']}",
        f"- Fact rows: {summary['rows_fact']}",
        f"- Pre run score: {summary['run_score']}",
        f"- Post run score: {summary['post_run_score']}",
        "",
        "Rule pass rates:",
        "",
    ]
    rows = conn.execute(
        """
        SELECT stage, rule_id, column_name, tested_count, failed_count, pass_rate
        FROM dq.rule_result
        WHERE run_id = %s
        ORDER BY stage, rule_id, column_name
        """,
        (summary["run_id"],),
    ).fetchall()
    for stage, rule_id, column_name, tested, failed, rate in rows:
        lines.append(
            f"- {stage} {rule_id} {column_name}: failed {failed} / tested {tested} = pass {rate}"
        )
    anomaly_iqr = scalar(conn, "SELECT count(*) FROM analytics.fact_electricity WHERE anomaly_iqr")
    anomaly_z = scalar(conn, "SELECT count(*) FROM analytics.fact_electricity WHERE anomaly_z")
    lines.extend(
        [
            "",
            f"- Fact rows flagged anomaly_iqr: {anomaly_iqr}",
            f"- Fact rows flagged anomaly_z: {anomaly_z}",
            "",
        ]
    )
    existing = path.read_text() if path.exists() else "# Build metrics\n\n"
    path.write_text(existing.rstrip() + "\n\n" + "\n".join(lines) + "\n")


def json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value))


if __name__ == "__main__":
    main()
