# Energy Data Quality & Insights Platform

Local pipeline for hourly electricity from the Building Data Genome Project 2. It loads an unchanged extract into PostgreSQL, checks data-quality rules, keeps rejected rows in quarantine, and publishes a small star schema plus two views for a Power BI report.

The running subset is Eagle and Mouse: 113 buildings and 1,982,472 hourly cells for 2016–2017. See [docs/subset.md](docs/subset.md).

BDG2 is Miller et al., Scientific Data, 2020, https://doi.org/10.1038/s41597-020-00712-x, repository https://github.com/buds-lab/building-data-genome-project-2. This project does not redistribute the CSVs. The profiled commit is `9b97ccbe90096aff42ed4fd6493bf7ae692d7118`. Check that repository's license before copying its files anywhere else.

## Layout

- `data/subset/electricity_buildings.txt` — 113 building ids
- `sql/ddl` — schemas `raw`, `staging`, `analytics`, `dq`
- `sql/dq` — rule catalogue, quarantine, and anomaly updates
- `sql/analytics/load.sql` — star schema load
- `src/pipeline.py` — extract, load, score, insights
- `docs/data_dictionary.md` — column dictionary
- `docs/build_metrics.md` — counts written by the pipeline
- `powerbi/README.md` — two-page report spec

`raw.electricity` is the allow-list only, stored wide, with the original cell text. The other 1,465 electricity columns are recorded in `raw.meter_column` and are not loaded as values. `raw.building` and `raw.weather` are the full files. Staging weather is Eagle and Mouse only.

Timestamps stay `timestamp without time zone`. The timezone names are IANA, but the files do not contain a repeated DST hour, so the pipeline does not convert them to UTC.

## Setup

PostgreSQL 16 listening on the local socket, and Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put `metadata.csv`, `weather.csv`, and `data/meters/raw/electricity.csv` in a directory. A flat cache directory also works. Point at it with `BDG2_DATA_DIR` (see `.env.example`).

```bash
python -m src.doctor
python -m src.pipeline --data-dir "$BDG2_DATA_DIR"
pytest
```

The pipeline is safe to run again. It replaces `raw`, `staging`, and `analytics`, and appends one `dq.pipeline_run` row. A second run over the same files should keep the same fact count and add one run row.

Power BI Desktop needs Windows. On this Mac, use the views described in `powerbi/README.md` and the SQL in `docs/insights.md`.

Schedule a weekly local rerun with cron, not a GitHub-hosted runner. A hosted runner cannot reach this database. `.github/workflows/ci.yml` only runs the unit tests.

```bash
bash scripts/install_cron.sh
```

That installs `0 6 * * 1` for `scripts/run_pipeline.sh`. Each run writes `logs/run_<id>.json` and appends measured counts to `docs/build_metrics.md`. Read the latest row with:

```sql
SELECT run_id, status, rows_staging, rows_fact, rows_quarantine, run_score, post_run_score, duration_seconds
FROM dq.pipeline_run
ORDER BY run_id DESC
LIMIT 5;
```

`docs/view_check.md` records the local substitute for the Power BI filter check.
