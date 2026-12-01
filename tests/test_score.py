from decimal import Decimal

import pytest

from src.score import pass_rate, summarize


def test_pass_rate_excludes_empty_rules():
    assert pass_rate(0, 0) is None
    assert pass_rate(1, 4) == Decimal("0.75")


def test_run_score_weights_rules_by_severity_and_tables_by_rows():
    results = [
        {"table": "meters", "column": "reading", "severity": "critical", "tested": 2, "failed": 1},
        {"table": "meters", "column": "reading", "severity": "medium", "tested": 1, "failed": 0},
        {"table": "weather", "column": "temp", "severity": "medium", "tested": 4, "failed": 0},
        {"table": "weather", "column": "unused", "severity": "low", "tested": 0, "failed": 0},
    ]
    summary = summarize(results, {"meters": 100, "weather": 25})
    # reading column: (0.5 * 4 + 1 * 2) / 6
    assert summary["columns"][0]["column"] == "reading"
    assert summary["columns"][0]["score"] == Decimal("4") / Decimal("6")
    assert summary["run_score"] == (
        (Decimal("4") / Decimal("6")) * 100 + Decimal(1) * 25
    ) / Decimal(125)


def test_missing_table_weight_is_an_error():
    with pytest.raises(KeyError):
        summarize(
            [{"table": "meters", "column": "reading", "severity": "low", "tested": 1, "failed": 0}],
            {},
        )
