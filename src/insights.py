"""Run the six analysis questions and write the measured results."""

import math
from collections import defaultdict
from pathlib import Path


def write_insights(conn, path: Path) -> None:
    sections = [
        "# Energy insights",
        "",
        "These figures were queried from `analytics.v_energy` after the pipeline run. They are not targets.",
        "",
        "## Peak hour",
        "",
        "```sql",
        """SELECT hour,
       round(avg(reading_value), 4) AS mean_kwh,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value)::numeric, 4) AS median_kwh
FROM analytics.v_energy
WHERE reading_value IS NOT NULL
GROUP BY hour
ORDER BY hour;""",
        "```",
        "",
        markdown_table(
            ["hour", "mean_kwh", "median_kwh"],
            conn.execute(
                """
                SELECT hour,
                       round(avg(reading_value), 4),
                       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value))::numeric, 4)
                FROM analytics.v_energy
                WHERE reading_value IS NOT NULL
                GROUP BY hour
                ORDER BY hour
                """
            ).fetchall(),
        ),
        "",
        "Hour with the highest mean, by primary use:",
        "",
        markdown_table(
            ["primaryspaceusage", "buildings", "peak_hour", "mean_kwh"],
            conn.execute(
                """
                WITH totals AS (
                  SELECT primaryspaceusage, count(DISTINCT building_id) AS buildings
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL
                  GROUP BY primaryspaceusage
                ),
                by_hour AS (
                  SELECT primaryspaceusage, hour, avg(reading_value) AS mean_kwh
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL
                  GROUP BY primaryspaceusage, hour
                ),
                ranked AS (
                  SELECT *, row_number() OVER (
                    PARTITION BY primaryspaceusage ORDER BY mean_kwh DESC, hour
                  ) AS rn
                  FROM by_hour
                )
                SELECT t.primaryspaceusage, t.buildings, r.hour, round(r.mean_kwh::numeric, 4)
                FROM ranked r
                JOIN totals t USING (primaryspaceusage)
                WHERE r.rn = 1
                ORDER BY t.buildings DESC, t.primaryspaceusage
                """
            ).fetchall(),
        ),
        "",
        "## Weekday vs weekend",
        "",
        "Median of each building's (weekday median - weekend median) / weekday median.",
        "",
        markdown_table(
            ["primaryspaceusage", "buildings", "median_relative_drop"],
            conn.execute(
                """
                WITH med AS (
                  SELECT building_id,
                         max(primaryspaceusage) AS primaryspaceusage,
                         percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value)
                           FILTER (WHERE NOT is_weekend) AS weekday_med,
                         percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value)
                           FILTER (WHERE is_weekend) AS weekend_med
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL
                  GROUP BY building_id
                )
                SELECT primaryspaceusage,
                       count(*) AS buildings,
                       round((percentile_cont(0.5) WITHIN GROUP (
                         ORDER BY (weekday_med - weekend_med) / NULLIF(weekday_med, 0)
                       ))::numeric, 4) AS median_relative_drop
                FROM med
                GROUP BY primaryspaceusage
                ORDER BY count(*) DESC, primaryspaceusage
                """
            ).fetchall(),
        ),
        "",
        "## Seasonality",
        "",
        "Sums use non-null hours only. `observed_hours` is the denominator.",
        "",
        markdown_table(
            ["year", "month", "kwh", "observed_hours"],
            conn.execute(
                """
                SELECT EXTRACT(YEAR FROM calendar_date)::int,
                       EXTRACT(MONTH FROM calendar_date)::int,
                       round(sum(reading_value)::numeric, 4),
                       count(reading_value)
                FROM analytics.v_energy
                GROUP BY 1, 2
                ORDER BY 1, 2
                """
            ).fetchall(),
        ),
        "",
        "## Building-type intensity",
        "",
        "Median across buildings of (sum of kWh / non-null hours / sqm).",
        "",
        markdown_table(
            ["primaryspaceusage", "buildings", "median_kwh_per_hour_per_sqm"],
            conn.execute(
                """
                WITH per_building AS (
                  SELECT building_id,
                         max(primaryspaceusage) AS primaryspaceusage,
                         max(sqm) AS sqm,
                         sum(reading_value) / count(reading_value) AS kwh_per_hour
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL AND sqm > 0
                  GROUP BY building_id
                )
                SELECT primaryspaceusage,
                       count(*) AS buildings,
                       round((percentile_cont(0.5) WITHIN GROUP (
                         ORDER BY kwh_per_hour / sqm
                       ))::numeric, 6) AS median_intensity
                FROM per_building
                GROUP BY primaryspaceusage
                ORDER BY count(*) DESC, primaryspaceusage
                """
            ).fetchall(),
        ),
        "",
        "## Weather correlation",
        "",
        spearman_section(conn),
        "",
        "## Outlier meters",
        "",
        "Highest share of IQR flags. Null share is shown beside it so a gap-heavy meter is not read as an operations outlier.",
        "",
        markdown_table(
            ["building_id", "site_id", "primaryspaceusage", "iqr_share", "null_share", "hours"],
            conn.execute(
                """
                SELECT building_id,
                       site_id,
                       primaryspaceusage,
                       round((count(*) FILTER (WHERE anomaly_iqr)::numeric / count(*)), 4),
                       round((count(*) FILTER (WHERE is_missing)::numeric / count(*)), 4),
                       count(*)
                FROM analytics.v_energy
                GROUP BY building_id, site_id, primaryspaceusage
                ORDER BY count(*) FILTER (WHERE anomaly_iqr)::numeric / count(*) DESC, building_id
                LIMIT 15
                """
            ).fetchall(),
        ),
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(sections) + "\n")


def spearman_section(conn) -> str:
    grouped: dict[str, list[tuple[float, float]]] = defaultdict(list)
    total_buildings = conn.execute(
        "SELECT count(DISTINCT building_id) FROM analytics.v_energy"
    ).fetchone()[0]
    rows = conn.execute(
        """
        SELECT building_id, reading_value, air_temperature
        FROM analytics.v_energy
        WHERE reading_value IS NOT NULL AND air_temperature IS NOT NULL
        ORDER BY building_id
        """
    ).fetchall()
    for building_id, reading, temperature in rows:
        grouped[building_id].append((float(reading), float(temperature)))
    coefficients = []
    short = 0
    undefined = 0
    for pairs in grouped.values():
        if len(pairs) < 720:
            short += 1
            continue
        xs = [pair[0] for pair in pairs]
        ys = [pair[1] for pair in pairs]
        coefficient = spearman(xs, ys)
        if coefficient is None:
            undefined += 1
        else:
            coefficients.append(coefficient)
    coefficients.sort()
    no_pairs = int(total_buildings) - len(grouped)
    if not coefficients:
        return "No building had 720 paired hours, so no Spearman coefficient was computed."
    midpoint = coefficients[len(coefficients) // 2]
    positive = sum(1 for value in coefficients if value > 0)
    negative = sum(1 for value in coefficients if value < 0)
    zeros = sum(1 for value in coefficients if value == 0)
    return "\n".join(
        [
            "Spearman rank correlation of hourly kWh and air temperature, buildings with at least 720 paired hours. Ties use average ranks.",
            "",
            f"- Buildings in the fact: {int(total_buildings)}",
            f"- Buildings with a coefficient: {len(coefficients)}",
            f"- Buildings with some pairs but under 720: {short}",
            f"- Buildings with no paired hours: {no_pairs}",
            f"- Buildings with pairs but no variation to correlate: {undefined}",
            f"- Median coefficient: {midpoint:.4f}",
            f"- Positive coefficients: {positive}",
            f"- Negative coefficients: {negative}",
            f"- Zero coefficients: {zeros}",
        ]
    )


def spearman(xs: list[float], ys: list[float]) -> float | None:
    return pearson(average_ranks(xs), average_ranks(ys))


def average_ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    index = 0
    while index < len(values):
        end = index
        while end + 1 < len(values) and values[order[end + 1]] == values[order[index]]:
            end += 1
        average = (index + end) / 2 + 1
        for position in range(index, end + 1):
            ranks[order[position]] = average
        index = end + 1
    return ranks


def pearson(xs: list[float], ys: list[float]) -> float | None:
    count = len(xs)
    if count == 0:
        return None
    mean_x = sum(xs) / count
    mean_y = sum(ys) / count
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    scale_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    scale_y = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if scale_x == 0 or scale_y == 0:
        return None
    return covariance / (scale_x * scale_y)


def markdown_table(headers: list[str], rows: list[tuple]) -> str:
    head = "| " + " | ".join(headers) + " |"
    rule = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join("" if value is None else str(value) for value in row) + " |" for row in rows]
    return "\n".join([head, rule, *body])
