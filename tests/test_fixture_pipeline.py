"""The planted-failure fixture is the SQL in tests/test_quarantine.py when Postgres is up.

This module only checks that duplicate building-hours are expressed as a failing check.
"""

from src.rules import load_rules


def test_u2_counts_duplicate_building_hours():
    rules = [rule for rule in load_rules() if rule["id"] == "U2"]
    assert rules
    sql = rules[0]["sql"].lower()
    assert "count(distinct timestamp_text)" in sql
