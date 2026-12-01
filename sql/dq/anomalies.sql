WITH stats AS (
  SELECT building_id,
         count(reading_value) AS n,
         percentile_cont(0.25) WITHIN GROUP (ORDER BY reading_value) AS q1,
         percentile_cont(0.75) WITHIN GROUP (ORDER BY reading_value) AS q3
  FROM staging.meter_reading_long
  WHERE reading_value IS NOT NULL
  GROUP BY building_id
),
bounds AS (
  SELECT building_id, q1, q3, (q3 - q1) AS iqr, n
  FROM stats
)
UPDATE staging.meter_reading_long m
SET anomaly_iqr = true
FROM bounds b
WHERE m.building_id = b.building_id
  AND m.reading_value IS NOT NULL
  AND b.n >= 24
  AND b.iqr > 0
  AND (
    m.reading_value < b.q1 - 1.5 * b.iqr
    OR m.reading_value > b.q3 + 1.5 * b.iqr
  );

-- @@statement
WITH med AS (
  SELECT building_id,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value) AS med
  FROM staging.meter_reading_long
  WHERE reading_value IS NOT NULL
  GROUP BY building_id
),
dev AS (
  SELECT m.building_id, abs(m.reading_value - med.med) AS absdev
  FROM staging.meter_reading_long m
  JOIN med ON med.building_id = m.building_id
  WHERE m.reading_value IS NOT NULL
),
mad AS (
  SELECT building_id,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY absdev) AS mad
  FROM dev
  GROUP BY building_id
)
UPDATE staging.meter_reading_long m
SET anomaly_z = true
FROM med, mad
WHERE m.building_id = med.building_id
  AND m.building_id = mad.building_id
  AND m.reading_value IS NOT NULL
  AND mad.mad > 0
  AND abs(m.reading_value - med.med) / (1.4826 * mad.mad) > 3;
