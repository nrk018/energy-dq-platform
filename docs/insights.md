# Energy insights

These figures were queried from `analytics.v_energy` after the pipeline run. They are not targets.

## Peak hour

```sql
SELECT hour,
       round(avg(reading_value), 4) AS mean_kwh,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY reading_value)::numeric, 4) AS median_kwh
FROM analytics.v_energy
WHERE reading_value IS NOT NULL
GROUP BY hour
ORDER BY hour;
```

| hour | mean_kwh | median_kwh |
| --- | --- | --- |
| 0 | 192.5795 | 101.2434 |
| 1 | 188.5986 | 99.0000 |
| 2 | 184.4878 | 95.1721 |
| 3 | 179.3864 | 90.6220 |
| 4 | 172.3238 | 82.0000 |
| 5 | 166.9862 | 76.9892 |
| 6 | 165.1209 | 75.5757 |
| 7 | 164.9229 | 74.7389 |
| 8 | 165.9828 | 74.4774 |
| 9 | 169.2330 | 76.3629 |
| 10 | 176.0301 | 81.4186 |
| 11 | 184.7432 | 90.0000 |
| 12 | 193.3522 | 100.4053 |
| 13 | 201.3690 | 106.7000 |
| 14 | 207.2954 | 108.9855 |
| 15 | 210.7888 | 110.6933 |
| 16 | 212.9079 | 111.9101 |
| 17 | 213.4862 | 112.0864 |
| 18 | 212.5275 | 112.0000 |
| 19 | 211.5357 | 111.3600 |
| 20 | 209.1343 | 109.7500 |
| 21 | 205.6314 | 107.9945 |
| 22 | 200.9108 | 105.6163 |
| 23 | 195.5360 | 102.3032 |

Hour with the highest mean, by primary use:

| primaryspaceusage | buildings | peak_hour | mean_kwh |
| --- | --- | --- | --- |
| Office | 40 | 17 | 137.1409 |
| Education | 26 | 19 | 361.1898 |
| Healthcare | 15 | 16 | 317.6947 |
| Entertainment/public assembly | 11 | 22 | 162.5841 |
| Lodging/residential | 10 | 2 | 65.9252 |
| Public services | 7 | 19 | 188.2123 |
| Food sales and service | 2 | 17 | 178.4444 |
| Technology/science | 1 | 14 | 198.0123 |

## Weekday vs weekend

Median of each building's (weekday median - weekend median) / weekday median.

| primaryspaceusage | buildings | median_relative_drop |
| --- | --- | --- |
| Office | 40 | 0.1201 |
| Education | 26 | 0.0596 |
| Healthcare | 15 | 0.0979 |
| Entertainment/public assembly | 11 | 0.0884 |
| Lodging/residential | 10 | 0.0420 |
| Public services | 7 | 0.1585 |
| Food sales and service | 2 | 0.0780 |
| Technology/science | 1 |  |

## Seasonality

Sums use non-null hours only. `observed_hours` is the denominator.

| year | month | kwh | observed_hours |
| --- | --- | --- | --- |
| 2016 | 1 | 16003484.1955 | 81087 |
| 2016 | 2 | 15302171.4188 | 75857 |
| 2016 | 3 | 15906457.5417 | 81079 |
| 2016 | 4 | 15609172.6742 | 78214 |
| 2016 | 5 | 15868462.6563 | 81347 |
| 2016 | 6 | 15701027.8280 | 79161 |
| 2016 | 7 | 15308076.8845 | 81740 |
| 2016 | 8 | 15941430.2004 | 81542 |
| 2016 | 9 | 15825067.0257 | 78782 |
| 2016 | 10 | 13941547.2759 | 81221 |
| 2016 | 11 | 15452044.8363 | 79178 |
| 2016 | 12 | 15350000.2248 | 81767 |
| 2017 | 1 | 15906239.3603 | 81979 |
| 2017 | 2 | 14741332.8908 | 75251 |
| 2017 | 3 | 16275442.9941 | 83326 |
| 2017 | 4 | 15503372.3300 | 80631 |
| 2017 | 5 | 15867097.3742 | 83173 |
| 2017 | 6 | 15439694.1804 | 80628 |
| 2017 | 7 | 16016857.7758 | 83299 |
| 2017 | 8 | 16022514.3329 | 83315 |
| 2017 | 9 | 15574820.5273 | 80628 |
| 2017 | 10 | 15505145.7900 | 83326 |
| 2017 | 11 | 14178878.2318 | 80632 |
| 2017 | 12 | 13460858.6485 | 83321 |

## Building-type intensity

Median across buildings of (sum of kWh / non-null hours / sqm).

| primaryspaceusage | buildings | median_kwh_per_hour_per_sqm |
| --- | --- | --- |
| Office | 40 | 0.015981 |
| Education | 26 | 0.022058 |
| Healthcare | 15 | 0.020260 |
| Entertainment/public assembly | 11 | 0.008883 |
| Lodging/residential | 10 | 0.011565 |
| Public services | 7 | 0.014790 |
| Food sales and service | 2 | 0.027266 |
| Technology/science | 1 | 0.030376 |

## Weather correlation

Spearman rank correlation of hourly kWh and air temperature, buildings with at least 720 paired hours. Ties use average ranks.

- Buildings in the fact: 113
- Buildings with a coefficient: 111
- Buildings with some pairs but under 720: 0
- Buildings with no paired hours: 1
- Buildings with pairs but no variation to correlate: 1
- Median coefficient: 0.0844
- Positive coefficients: 75
- Negative coefficients: 36
- Zero coefficients: 0

## Outlier meters

Highest share of IQR flags. Null share is shown beside it so a gap-heavy meter is not read as an operations outlier.

| building_id | site_id | primaryspaceusage | iqr_share | null_share | hours |
| --- | --- | --- | --- | --- | --- |
| Eagle_assembly_Candice | Eagle | Entertainment/public assembly | 0.2336 | 0.0000 | 17544 |
| Eagle_assembly_Josie | Eagle | Entertainment/public assembly | 0.1703 | 0.0128 | 17544 |
| Eagle_education_Paul | Eagle | Education | 0.1703 | 0.0000 | 17544 |
| Eagle_education_Sheena | Eagle | Education | 0.1703 | 0.0000 | 17544 |
| Eagle_assembly_Latrina | Eagle | Entertainment/public assembly | 0.1260 | 0.0000 | 17544 |
| Eagle_office_Norbert | Eagle | Office | 0.1139 | 0.0000 | 17544 |
| Eagle_office_Jeff | Eagle | Office | 0.1077 | 0.0000 | 17544 |
| Mouse_health_Justin | Mouse | Healthcare | 0.1063 | 0.0000 | 17544 |
| Eagle_lodging_Terri | Eagle | Lodging/residential | 0.1048 | 0.0000 | 17544 |
| Mouse_health_Estela | Mouse | Healthcare | 0.0953 | 0.0000 | 17544 |
| Eagle_education_Maragret | Eagle | Education | 0.0938 | 0.0001 | 17544 |
| Eagle_education_Wesley | Eagle | Education | 0.0914 | 0.0000 | 17544 |
| Eagle_office_Amanda | Eagle | Office | 0.0880 | 0.0000 | 17544 |
| Eagle_office_Flossie | Eagle | Office | 0.0874 | 0.0000 | 17544 |
| Eagle_office_Remedios | Eagle | Office | 0.0818 | 0.0000 | 17544 |

