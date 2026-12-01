"""Column, table, and run scores from dq.rule_result only."""


def pass_rate(failed: int, tested: int) -> float | None:
    if tested == 0:
        return None
    return 1 - (failed / tested)


def weighted_mean(pairs: list[tuple[float, float]]) -> float | None:
    numerator = 0.0
    denominator = 0.0
    for value, weight in pairs:
        numerator += value * weight
        denominator += weight
    if denominator == 0:
        return None
    return numerator / denominator


WEIGHT_TABLES = ("meter_reading_long", "building", "weather")


def score_run(conn, run_id: int, row_weights: dict[str, int]) -> dict[str, float | None]:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM dq.column_score WHERE run_id = %s", (run_id,))
        cur.execute("DELETE FROM dq.table_score WHERE run_id = %s", (run_id,))
        cur.execute(
            """
            INSERT INTO dq.column_score (run_id, stage, table_name, column_name, score, rule_count)
            SELECT run_id, stage, table_name, column_name,
                   SUM(pass_rate * weight) / SUM(weight),
                   COUNT(*)
            FROM dq.rule_result
            WHERE run_id = %s AND tested_count > 0 AND pass_rate IS NOT NULL
            GROUP BY run_id, stage, table_name, column_name
            """,
            (run_id,),
        )
        cur.execute(
            """
            INSERT INTO dq.table_score (run_id, stage, table_name, score, row_weight)
            SELECT run_id, stage, table_name,
                   SUM(pass_rate * weight) / SUM(weight),
                   %s
            FROM dq.rule_result
            WHERE run_id = %s AND tested_count > 0 AND pass_rate IS NOT NULL
              AND table_name = 'meter_reading_long'
            GROUP BY run_id, stage, table_name
            """,
            (row_weights.get("meter_reading_long", 0), run_id),
        )
        for table in ("building", "weather"):
            cur.execute(
                """
                INSERT INTO dq.table_score (run_id, stage, table_name, score, row_weight)
                SELECT run_id, stage, table_name,
                       SUM(pass_rate * weight) / SUM(weight),
                       %s
                FROM dq.rule_result
                WHERE run_id = %s AND tested_count > 0 AND pass_rate IS NOT NULL
                  AND table_name = %s
                GROUP BY run_id, stage, table_name
                """,
                (row_weights.get(table, 0), run_id, table),
            )
        cur.execute(
            """
            SELECT stage, SUM(score * row_weight) / NULLIF(SUM(row_weight), 0) AS score
            FROM dq.table_score
            WHERE run_id = %s
            GROUP BY stage
            """,
            (run_id,),
        )
        scores = {row["stage"]: float(row["score"]) if row["score"] is not None else None for row in cur.fetchall()}
    conn.commit()
    return scores
