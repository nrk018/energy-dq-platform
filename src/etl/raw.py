"""Load source CSVs into raw.* as text, with no casts."""

from pathlib import Path

from src.db import qident


def _statements_from_header(header: list[str]) -> str:
    cols = ",\n".join(f"  {qident(name)} text" for name in header)
    return cols


def _read_header(path: Path) -> list[str]:
    with path.open(newline="") as handle:
        line = handle.readline().rstrip("\n").rstrip("\r")
    header = line.split(",")
    if len(header) != len(set(header)):
        raise ValueError(f"duplicate header columns in {path}")
    return header


def _replace_table(cur, table: str, header: list[str]) -> None:
    cur.execute(f"DROP TABLE IF EXISTS raw.{table}")
    cur.execute(
        f"""
        CREATE TABLE raw.{table} (
          load_id bigint NOT NULL,
          source_file text NOT NULL,
          source_row_number bigint NOT NULL,
          {_statements_from_header(header)}
        )
        """
    )


def _copy_into(cur, table: str, path: Path, header: list[str], load_id: int, source_name: str) -> int:
    scratch = f"_import_{table}"
    cur.execute(f"DROP TABLE IF EXISTS raw.{scratch}")
    data_cols = ",\n".join(f"  {qident(name)} text" for name in header)
    cur.execute(
        f"""
        CREATE UNLOGGED TABLE raw.{scratch} (
          row_id bigserial PRIMARY KEY,
          {data_cols}
        )
        """
    )
    column_list = ", ".join(qident(name) for name in header)
    with path.open("rb") as handle:
        with cur.copy(
            f"COPY raw.{scratch} ({column_list}) FROM STDIN WITH (FORMAT csv, HEADER true)"
        ) as copy:
            while chunk := handle.read(1024 * 1024):
                copy.write(chunk)
    insert_cols = ", ".join(qident(name) for name in header)
    cur.execute(
        f"""
        INSERT INTO raw.{table} (load_id, source_file, source_row_number, {insert_cols})
        SELECT %s, %s, row_id, {insert_cols}
        FROM raw.{scratch}
        """,
        (load_id, source_name),
    )
    cur.execute(f"SELECT count(*) AS n FROM raw.{table}")
    count = cur.fetchone()["n"]
    cur.execute(f"DROP TABLE raw.{scratch}")
    return count


def load_raw(conn, data_dir: Path, load_id: int) -> dict[str, int]:
    specs = {
        "metadata": data_dir / "metadata.csv",
        "weather": data_dir / "weather.csv",
        "electricity": data_dir / "electricity.csv",
    }
    counts = {}
    with conn.cursor() as cur:
        for table, path in specs.items():
            if not path.exists():
                raise FileNotFoundError(path)
            header = _read_header(path)
            _replace_table(cur, table, header)
            counts[table] = _copy_into(cur, table, path, header, load_id, path.name)
    conn.commit()
    return counts
