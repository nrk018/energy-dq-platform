"""Column, table, and run scores from measured rule results."""

from decimal import Decimal

WEIGHTS = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
}


def pass_rate(failed: int, tested: int) -> Decimal | None:
    if tested == 0:
        return None
    return (Decimal(tested) - Decimal(failed)) / Decimal(tested)


def _weighted_average(parts: list[tuple[Decimal, int]]) -> Decimal | None:
    total_weight = sum(weight for _, weight in parts)
    if total_weight == 0:
        return None
    return sum(value * weight for value, weight in parts) / Decimal(total_weight)


def summarize(results: list[dict], table_weights: dict[str, int]) -> dict:
    """Score one stage.

    Each result needs table, column, severity, tested, and failed.
    A rule with tested = 0 is stored by the caller but left out of the averages.
    Run score weights each table score by table_weights[table].
    """
    usable = []
    for row in results:
        rate = pass_rate(int(row["failed"]), int(row["tested"]))
        if rate is None:
            continue
        usable.append(
            {
                **row,
                "pass_rate": rate,
                "weight": WEIGHTS[row["severity"]],
            }
        )

    column_scores = []
    grouped: dict[tuple[str, str], list] = {}
    for row in usable:
        grouped.setdefault((row["table"], row["column"]), []).append(row)
    for (table, column), rows in sorted(grouped.items()):
        column_scores.append(
            {
                "table": table,
                "column": column,
                "score": _weighted_average([(r["pass_rate"], r["weight"]) for r in rows]),
            }
        )

    table_scores = []
    by_table: dict[str, list] = {}
    for row in usable:
        by_table.setdefault(row["table"], []).append(row)
    for table, rows in sorted(by_table.items()):
        if table not in table_weights:
            raise KeyError(f"missing row-count weight for {table}")
        table_scores.append(
            {
                "table": table,
                "score": _weighted_average([(r["pass_rate"], r["weight"]) for r in rows]),
                "row_count": int(table_weights[table]),
            }
        )

    run_score = _weighted_average(
        [
            (row["score"], row["row_count"])
            for row in table_scores
            if row["score"] is not None and row["row_count"] > 0
        ]
    )
    return {
        "columns": column_scores,
        "tables": table_scores,
        "run_score": run_score,
    }
