"""Database connection and SQL script helpers."""

from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"


def connect(dbname: str = "energy_dq") -> psycopg.Connection:
    return psycopg.connect(f"dbname={dbname}", autocommit=False)


def ensure_database() -> None:
    with psycopg.connect("dbname=postgres", autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            ("energy_dq",),
        ).fetchone()
        if exists is None:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier("energy_dq")))


def execute_script(conn: psycopg.Connection, path: Path, params: dict | None = None) -> None:
    for statement in executable_statements(path.read_text()):
        if params and "%(run_id)s" in statement:
            conn.execute(statement, params)
        else:
            conn.execute(statement)


def executable_statements(text: str) -> list[str]:
    statements = []
    for chunk in text.split(";"):
        code = [
            line
            for line in chunk.splitlines()
            if line.strip() and not line.strip().startswith("--")
        ]
        if code:
            statements.append(chunk.strip())
    return statements


def reset_data_schemas(conn: psycopg.Connection) -> None:
    conn.execute("DROP SCHEMA IF EXISTS analytics CASCADE")
    conn.execute("DROP SCHEMA IF EXISTS staging CASCADE")
    conn.execute("DROP SCHEMA IF EXISTS raw CASCADE")
    # dq tables live across runs. Views in analytics reference them, so create dq first.
    for name in ("01_schemas.sql", "02_dq.sql", "03_raw.sql", "04_staging.sql", "05_analytics.sql"):
        execute_script(conn, SQL_DIR / "ddl" / name)
