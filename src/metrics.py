"""Write docs/build_metrics.md from dq tables and the fact flags. No hand-entered rates."""

from psycopg.rows import dict_row

from src.db import ROOT, connect


def main() -> None:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT * FROM dq.pipeline_run ORDER BY run_id")
            runs = cur.fetchall()
            cur.execute(
                """
                SELECT run_id, stage, rule_id, column_name, tested_count, failed_count, pass_rate
                FROM dq.rule_result
                ORDER BY run_id, stage, rule_id, column_name
                """
            )
            rules = cur.fetchall()
            cur.execute(
                """
                SELECT
                  count(*) FILTER (WHERE anomaly_iqr) AS iqr_rows,
                  count(*) FILTER (WHERE anomaly_z) AS z_rows,
                  count(*) FILTER (WHERE anomaly_iqr OR anomaly_z) AS either_rows,
                  count(*) AS fact_rows
                FROM analytics.fact_electricity
                """
            )
            anomalies = cur.fetchone()
            cur.execute("SELECT count(*) AS n FROM analytics.dim_building")
            buildings = cur.fetchone()["n"]
    lines = [
        "# Build metrics",
        "",
        "Taken from `dq.pipeline_run`, `dq.rule_result`, and `analytics.fact_electricity` at the time this file was written.",
        "",
        f"- Buildings in dim_building: {buildings}",
        f"- Fact rows: {anomalies['fact_rows']}",
        f"- Rows with anomaly_iqr: {anomalies['iqr_rows']}",
        f"- Rows with anomaly_z: {anomalies['z_rows']}",
        f"- Rows with either anomaly flag: {anomalies['either_rows']}",
        "",
        "## Runs",
        "",
        "| run_id | status | rules_executed | rows_fact | rows_quarantine | run_score | duration_seconds |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in runs:
        lines.append(
            f"| {run['run_id']} | {run['status']} | {run['rules_executed']} | {run['rows_fact']} | "
            f"{run['rows_quarantine']} | {run['run_score']} | {run['duration_seconds']} |"
        )
    lines += ["", "## Rule pass rates", "", "| run_id | stage | rule | column | tested | failed | pass_rate |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for rule in rules:
        lines.append(
            f"| {rule['run_id']} | {rule['stage']} | {rule['rule_id']} | {rule['column_name']} | "
            f"{rule['tested_count']} | {rule['failed_count']} | {rule['pass_rate']} |"
        )
    lines.append("")
    path = ROOT / "docs" / "build_metrics.md"
    path.write_text("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
