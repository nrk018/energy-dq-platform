"""Load the data-quality catalogue and store one result row per check."""

import re
from pathlib import Path

from psycopg.rows import dict_row

from src.db import SQL_DIR
from src.score import pass_rate

REQUIRED = (
    "id",
    "stage",
    "table",
    "column",
    "severity",
)


def parse_rules(text: str) -> list[dict]:
    rules = []
    for chunk in re.split(r"(?:^|\n)-- @@rule\n", text):
        lines = [line.rstrip() for line in chunk.strip().splitlines()]
        if not lines:
            continue
        header = {}
        sql_lines = []
        in_sql = False
        for line in lines:
            if line.startswith("-- "):
                key, _, value = line[3:].partition(":")
                if key.strip() in REQUIRED or key.strip() == "post-table":
                    header[key.strip()] = value.strip()
                    continue
            if line.startswith("--"):
                continue
            if line.strip() == "" and not in_sql:
                continue
            in_sql = True
            sql_lines.append(line)
        if not header and not sql_lines:
            continue
        missing = [key for key in REQUIRED if key not in header]
        if missing:
            raise ValueError(f"rule is missing {missing}: {header}")
        if header["stage"] not in {"pre", "post", "both"}:
            raise ValueError(f"bad stage on {header['id']}")
        rules.append(
            {
                "id": header["id"],
                "stage": header["stage"],
                "table": header["table"],
                "post_table": header.get("post-table"),
                "column": header["column"],
                "severity": header["severity"],
                "sql": "\n".join(sql_lines).strip().rstrip(";"),
            }
        )
    return rules


def load_rules() -> list[dict]:
    return parse_rules((SQL_DIR / "dq" / "rules.sql").read_text())


def _stages(rule: dict) -> list[tuple[str, str]]:
    if rule["stage"] == "pre":
        return [("pre", rule["sql"])]
    if rule["stage"] == "post":
        return [("post", rule["sql"])]
    post_sql = rule["sql"]
    if rule["post_table"]:
        post_sql = rule["sql"].replace(rule["table"], rule["post_table"])
    return [("pre", rule["sql"]), ("post", post_sql)]


def run_rules(conn, run_id: int, stage: str) -> int:
    """Execute every check for one stage. Returns the number of result rows inserted."""
    inserted = 0
    with conn.cursor(row_factory=dict_row) as cur:
        for rule in load_rules():
            for rule_stage, statement in _stages(rule):
                if rule_stage != stage:
                    continue
                cur.execute(statement)
                row = cur.fetchone()
                tested = int(row["tested"])
                failed = int(row["failed"])
                rate = pass_rate(failed, tested)
                cur.execute(
                    """
                    INSERT INTO dq.rule_result (
                      run_id, rule_id, stage, table_name, column_name, severity,
                      tested_count, failed_count, pass_rate
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        run_id,
                        rule["id"],
                        stage,
                        rule["post_table"] if stage == "post" and rule["post_table"] else rule["table"],
                        rule["column"],
                        rule["severity"],
                        tested,
                        failed,
                        rate,
                    ),
                )
                inserted += 1
    return inserted
