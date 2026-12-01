"""Six measured questions. Sentences use only values returned by the queries."""

from src.db import ROOT, connect


def write_insights() -> None:
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT hour, avg(reading_value) AS mean_kwh,
                       percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value) AS median_kwh,
                       count(reading_value) AS observed
                FROM analytics.v_energy
                GROUP BY hour
                ORDER BY hour
                """
            )
            by_hour = cur.fetchall()
            cur.execute(
                """
                SELECT primaryspaceusage, hour, avg(reading_value) AS mean_kwh, count(reading_value) AS observed
                FROM analytics.v_energy
                WHERE primaryspaceusage IN ('Office', 'Education')
                GROUP BY 1, 2
                ORDER BY 1, 2
                """
            )
            by_use_hour = cur.fetchall()
            cur.execute(
                """
                WITH med AS (
                  SELECT building_id, primaryspaceusage, is_weekend,
                         percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value) AS med
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL
                  GROUP BY 1, 2, 3
                ), paired AS (
                  SELECT w.building_id, w.primaryspaceusage, w.med AS weekday_med, e.med AS weekend_med
                  FROM med w
                  JOIN med e ON e.building_id = w.building_id AND e.is_weekend AND NOT w.is_weekend
                )
                SELECT primaryspaceusage,
                       count(*) AS buildings,
                       count(*) FILTER (WHERE weekend_med < weekday_med) AS weekend_lower,
                       percentile_cont(0.5) WITHIN GROUP (
                         ORDER BY (weekday_med - weekend_med) / NULLIF(weekday_med, 0)
                       ) AS median_relative_drop
                FROM paired
                WHERE weekday_med IS NOT NULL AND weekday_med <> 0
                GROUP BY 1
                ORDER BY 1
                """
            )
            weekend = cur.fetchall()
            cur.execute(
                """
                SELECT year, month,
                       sum(reading_value) AS sum_kwh,
                       count(reading_value) AS observed,
                       count(*) AS hours
                FROM analytics.v_energy
                GROUP BY 1, 2
                ORDER BY 1, 2
                """
            )
            months = cur.fetchall()
            cur.execute(
                """
                WITH per_building AS (
                  SELECT building_id, primaryspaceusage, sqm,
                         sum(reading_value) / count(reading_value) / sqm AS kwh_per_hour_per_sqm
                  FROM analytics.v_energy
                  WHERE reading_value IS NOT NULL AND sqm > 0
                  GROUP BY 1, 2, 3
                )
                SELECT primaryspaceusage,
                       count(*) AS buildings,
                       percentile_cont(0.5) WITHIN GROUP (ORDER BY kwh_per_hour_per_sqm) AS median_intensity
                FROM per_building
                GROUP BY 1
                ORDER BY median_intensity DESC
                """
            )
            intensity = cur.fetchall()
            cur.execute(
                """
                SELECT building_id, reading_value, air_temperature
                FROM analytics.v_energy
                WHERE reading_value IS NOT NULL AND air_temperature IS NOT NULL
                """
            )
            pairs = cur.fetchall()
            cur.execute(
                """
                SELECT building_id, site_id, primaryspaceusage,
                       avg(CASE WHEN is_missing THEN 1 ELSE 0 END) AS null_rate,
                       avg(CASE WHEN anomaly_iqr THEN 1 ELSE 0 END) AS anomaly_share,
                       count(*) AS hours
                FROM analytics.v_energy
                GROUP BY 1, 2, 3
                ORDER BY anomaly_share DESC, null_rate DESC
                LIMIT 15
                """
            )
            outliers = cur.fetchall()

    import pandas as pd

    frame = pd.DataFrame(pairs)
    spearman_rows = []
    if not frame.empty:
        for building_id, group in frame.groupby("building_id"):
            if len(group) < 720:
                continue
            coefficient = group["reading_value"].corr(group["air_temperature"], method="spearman")
            spearman_rows.append((building_id, float(coefficient), len(group)))
    coefficients = [row[1] for row in spearman_rows]
    coefficients_sorted = sorted(coefficients)

    def fmt(value):
        if value is None:
            return "null"
        return f"{float(value):.6g}"

    peak = max(by_hour, key=lambda row: row["mean_kwh"] or 0)
    trough = min(by_hour, key=lambda row: row["mean_kwh"] or 0)

    def peak_for(use: str):
        rows = [row for row in by_use_hour if row["primaryspaceusage"] == use and row["mean_kwh"] is not None]
        if not rows:
            return None
        return max(rows, key=lambda row: row["mean_kwh"])

    office_peak = peak_for("Office")
    education_peak = peak_for("Education")

    def season_rate(year: int, months_in: set[int]) -> float | None:
        chosen = [row for row in months if int(row["year"]) == year and int(row["month"]) in months_in and row["observed"]]
        observed = sum(row["observed"] for row in chosen)
        total = sum(row["sum_kwh"] or 0 for row in chosen)
        if not observed:
            return None
        return float(total) / observed

    lines = [
        "# Energy insights",
        "",
        "Each figure is the result of the query named under it. Nothing here is a target.",
        "",
        "## 1. Peak hour",
        "",
        "Mean and median kWh by hour from `analytics.v_energy`.",
        "",
        "| hour | mean kWh | median kWh | observed |",
        "| --- | --- | --- | --- |",
        *[
            f"| {row['hour']} | {fmt(row['mean_kwh'])} | {fmt(row['median_kwh'])} | {row['observed']} |"
            for row in by_hour
        ],
        "",
        f"The highest mean hour is {peak['hour']} at {fmt(peak['mean_kwh'])} kWh. The lowest mean hour is {trough['hour']} at {fmt(trough['mean_kwh'])} kWh.",
    ]
    if office_peak and education_peak:
        lines.append(
            f"Office mean peaks at hour {office_peak['hour']} ({fmt(office_peak['mean_kwh'])} kWh, {office_peak['observed']} observed hours). "
            f"Education mean peaks at hour {education_peak['hour']} ({fmt(education_peak['mean_kwh'])} kWh, {education_peak['observed']} observed hours)."
        )
    lines += ["", "## 2. Weekday vs weekend", "", "Median hourly kWh by building, then (weekday median - weekend median) / weekday median.", ""]
    lines.append("| use type | buildings | weekend median lower | median relative drop |")
    lines.append("| --- | --- | --- | --- |")
    for row in weekend:
        lines.append(
            f"| {row['primaryspaceusage']} | {row['buildings']} | {row['weekend_lower']} | {fmt(row['median_relative_drop'])} |"
        )
    lines += ["", "## 3. Seasonality", "", "Monthly sum of kWh and the count of non-null hours.", ""]
    lines.append("| year | month | sum kWh | observed hours | hour rows |")
    lines.append("| --- | --- | --- | --- | --- |")
    for row in months:
        lines.append(
            f"| {row['year']} | {row['month']} | {fmt(row['sum_kwh'])} | {row['observed']} | {row['hours']} |"
        )
    for year in (2016, 2017):
        summer = season_rate(year, {6, 7, 8})
        winter = season_rate(year, {12, 1, 2})
        if summer is not None and winter is not None:
            direction = "higher" if summer > winter else "lower" if summer < winter else "equal"
            lines.append(
                f"{year}: summer (Jun-Aug) mean kWh per observed hour is {summer:.6g}, winter (Dec-Feb) is {winter:.6g}. Summer is {direction} than winter."
            )
    lines += ["", "## 4. Building-type intensity", "", "Median of building-level kWh per observed hour per sqm.", ""]
    lines.append("| use type | buildings | median kWh per hour per sqm |")
    lines.append("| --- | --- | --- | --- |")
    for row in intensity:
        lines.append(f"| {row['primaryspaceusage']} | {row['buildings']} | {fmt(row['median_intensity'])} |")
    if len(intensity) >= 2:
        lines.append(
            f"The highest median intensity in this subset is {intensity[0]['primaryspaceusage']} "
            f"({fmt(intensity[0]['median_intensity'])}, {intensity[0]['buildings']} buildings). "
            f"The lowest is {intensity[-1]['primaryspaceusage']} "
            f"({fmt(intensity[-1]['median_intensity'])}, {intensity[-1]['buildings']} buildings)."
        )
    lines += ["", "## 5. Weather correlation", "", "Spearman correlation of hourly kWh and air temperature. Buildings with fewer than 720 paired hours are excluded.", ""]
    if coefficients_sorted:
        median_coef = coefficients_sorted[len(coefficients_sorted) // 2]
        positive = sum(1 for value in coefficients if value > 0)
        negative = sum(1 for value in coefficients if value < 0)
        lines.append(f"Buildings included: {len(coefficients)}.")
        lines.append(f"Median Spearman coefficient: {median_coef:.6g}.")
        lines.append(f"Positive coefficients: {positive}. Negative coefficients: {negative}.")
    else:
        lines.append("No building had 720 paired hours.")
    lines += ["", "## 6. Outlier meters", "", "Top 15 buildings by share of rows flagged `anomaly_iqr`. A null rate above 0.05 is the profile threshold used to separate a data-health reading from an operations reading.", ""]
    lines.append("| building | site | use | null rate | IQR anomaly share | hours |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for row in outliers:
        lines.append(
            f"| {row['building_id']} | {row['site_id']} | {row['primaryspaceusage']} | {fmt(row['null_rate'])} | {fmt(row['anomaly_share'])} | {row['hours']} |"
        )
    if outliers:
        top = outliers[0]
        kind = "data-health" if float(top["null_rate"]) > 0.05 else "operations"
        lines.append(
            f"The highest IQR-anomaly share is {top['building_id']} at {fmt(top['anomaly_share'])}, with null rate {fmt(top['null_rate'])}. "
            f"Using the 0.05 null-rate threshold, that reading is {kind}."
        )
    path = ROOT / "docs" / "insights.md"
    path.write_text("\n".join(lines) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    write_insights()
