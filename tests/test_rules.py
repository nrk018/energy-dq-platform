from pathlib import Path

from src.rules import parse_rules

ROOT = Path(__file__).resolve().parents[1]


def test_catalogue_has_the_planned_rule_ids():
    rules = parse_rules((ROOT / "sql" / "dq" / "rules.sql").read_text())
    ids = {rule["id"] for rule in rules}
    expected = {
        "C1", "C2", "C3", "C4", "C5",
        "V1", "V2", "V3", "V4", "V5", "V6",
        "U1", "U2", "U3",
        "K1", "K2", "K3", "K4",
        "A1", "A2",
    }
    assert expected <= ids
    assert len(ids) >= 15
    assert all(rule["sql"].lower().startswith(("select", "with")) for rule in rules)


def test_allow_list_is_eagle_and_mouse():
    ids = [
        line.strip()
        for line in (ROOT / "data" / "subset" / "electricity_buildings.txt").read_text().splitlines()
        if line.strip()
    ]
    assert len(ids) == 113
    assert sum(building_id.startswith("Eagle_") for building_id in ids) == 106
    assert sum(building_id.startswith("Mouse_") for building_id in ids) == 7
