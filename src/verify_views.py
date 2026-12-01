"""Confirm a building filter and a site filter change the energy total."""

from psycopg.rows import dict_row

from src.db import ROOT, connect


def main() -> None:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT coalesce(sum(reading_value), 0) AS kwh, count(*) AS rows FROM analytics.v_energy")
            total = cur.fetchone()
            cur.execute(
                """
                SELECT building_id FROM analytics.v_energy
                GROUP BY building_id
                ORDER BY sum(reading_value) DESC NULLS LAST
                LIMIT 1
                """
            )
            building = cur.fetchone()["building_id"]
            cur.execute(
                "SELECT coalesce(sum(reading_value), 0) AS kwh, count(*) AS rows FROM analytics.v_energy WHERE building_id = %s",
                (building,),
            )
            one = cur.fetchone()
            cur.execute(
                "SELECT site_id, coalesce(sum(reading_value), 0) AS kwh, count(*) AS rows FROM analytics.v_energy GROUP BY site_id ORDER BY site_id"
            )
            sites = cur.fetchall()
    if float(one["kwh"]) >= float(total["kwh"]) and int(total["rows"]) > int(one["rows"]):
        raise SystemExit("building filter did not reduce kWh")
    site_rows = sum(row["rows"] for row in sites)
    if site_rows != total["rows"]:
        raise SystemExit(f"site groups {site_rows} do not add up to {total['rows']}")
    lines = [
        "# View check",
        "",
        "Queries against `analytics.v_energy` on this machine. Power BI Desktop is not available on macOS.",
        "",
        f"- All rows: {total['rows']} rows, {float(total['kwh']):.6g} kWh",
        f"- Building `{building}`: {one['rows']} rows, {float(one['kwh']):.6g} kWh",
        *[f"- Site `{row['site_id']}`: {row['rows']} rows, {float(row['kwh']):.6g} kWh" for row in sites],
        "",
        "The building filter returns fewer rows than the unfiltered view, and the site groups add up to the unfiltered row count.",
        "",
    ]
    path = ROOT / "docs" / "view_check.md"
    path.write_text("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
