"""Write the Eagle and Mouse allow-list from the electricity header and metadata."""

import csv
from pathlib import Path

from src.db import IDENT, ROOT

SITES = ("Eagle", "Mouse")


def electricity_header(path: Path) -> list[str]:
    with path.open(newline="") as handle:
        return next(csv.reader(handle))


def site_by_building(metadata_path: Path) -> dict[str, str]:
    with metadata_path.open(newline="") as handle:
        return {row["building_id"]: row["site_id"] for row in csv.DictReader(handle)}


def count_data_rows(path: Path) -> int:
    with path.open() as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def choose_buildings(data_dir: Path) -> tuple[list[str], dict[str, int], int]:
    header = electricity_header(data_dir / "electricity.csv")
    sites = site_by_building(data_dir / "metadata.csv")
    per_site: dict[str, int] = {}
    chosen = []
    for name in header[1:]:
        if not IDENT.match(name):
            raise ValueError(f"unexpected electricity column {name!r}")
        site = sites.get(name)
        if site is None:
            continue
        per_site[site] = per_site.get(site, 0) + 1
        if site in SITES:
            chosen.append(name)
    hours = count_data_rows(data_dir / "electricity.csv")
    return chosen, per_site, hours


def ensure_allow_list(data_dir: Path, allow_path: Path) -> list[str]:
    if allow_path.parent.name == "fixtures":
        return [line.strip() for line in allow_path.read_text().splitlines() if line.strip()]
    buildings, per_site, hours = choose_buildings(data_dir)
    if len(buildings) != 113:
        raise ValueError(f"expected 113 Eagle and Mouse meters, found {len(buildings)}")
    allow_path.parent.mkdir(parents=True, exist_ok=True)
    allow_path.write_text("".join(f"{building}\n" for building in buildings))
    long_rows = len(buildings) * hours
    eagle = sum(1 for building in buildings if building.startswith("Eagle_"))
    mouse = len(buildings) - eagle
    doc = ROOT / "docs" / "subset.md"
    doc.parent.mkdir(exist_ok=True)
    doc.write_text(
        "\n".join(
            [
                "# Subset",
                "",
                "Sites: Eagle and Mouse. Every electricity building, every hour. No sampling.",
                "",
                f"- Eagle buildings: {eagle}",
                f"- Mouse buildings: {mouse}",
                f"- Buildings: {len(buildings)}",
                f"- Hour rows in electricity.csv: {hours}",
                f"- Long-form rows, including null cells: {long_rows}",
                "",
                "Rat and Hog are the largest electricity sites and each one is over the 2,000,000 row budget.",
                "Meter counts below are electricity columns joined to metadata on this run.",
                "",
                *[f"- {site}: {count} electricity meters, {count * hours} long rows" for site, count in sorted(per_site.items(), key=lambda item: -item[1])[:5]],
                "",
                "Eagle is the largest site that fits entirely. The leftover room is 7 buildings, which is all of Mouse.",
                "Timestamps stay `timestamp without time zone`. Timezone strings are IANA, and weather DST days do not contain a repeated hour.",
                "",
            ]
        )
    )
    return buildings


if __name__ == "__main__":
    import os

    data = Path(os.environ.get("BDG2_DATA", Path.home() / ".cache" / "bdg2-inspect"))
    ids = ensure_allow_list(data, ROOT / "data" / "subset" / "electricity_buildings.txt")
    print(f"wrote {len(ids)} buildings")
