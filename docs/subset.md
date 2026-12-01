# Subset

Source commit: `9b97ccbe90096aff42ed4fd6493bf7ae692d7118` on `buds-lab/building-data-genome-project-2`.

Electricity is a wide file with 1,578 building columns and 17,544 hours. Keeping every cell would be 27,684,432 rows. The local budget is 2,000,000 long rows, which is 113 buildings because `floor(2000000 / 17544) = 113`.

Rat (305 meters, 5,350,920 rows) and Hog (152 meters, 2,666,688 rows) each exceed that budget. Eagle is the largest site that fits entirely (106 meters). The remaining room is 7 buildings, which is all of Mouse.

- Sites: Eagle (`US/Eastern`), Mouse (`Europe/London`)
- Buildings: 113 (106 Eagle, 7 Mouse)
- Hours: 17,544, from `2016-01-01 00:00:00` through `2017-12-31 23:00:00`
- Long rows, including null cells: 1,982,472
- Allow-list: `data/subset/electricity_buildings.txt`

No buildings were sampled, and no hours were sampled. The published unit is kWh; the file has no unit column.
