"""Check the local Python and PostgreSQL setup."""

import sys

import pandas
import psycopg
import sqlalchemy

from src.db import connect, ensure_database


def main() -> None:
    print(f"python {sys.version.split()[0]}")
    print(f"pandas {pandas.__version__}")
    print(f"sqlalchemy {sqlalchemy.__version__}")
    print(f"psycopg {psycopg.__version__}")
    ensure_database()
    with connect() as conn:
        version = conn.execute("SELECT version()").fetchone()[0]
        print(version)
        ensure_schemas(conn)
        conn.commit()
        rows = conn.execute(
            """
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN ('raw', 'staging', 'analytics', 'dq')
            ORDER BY schema_name
            """
        ).fetchall()
    print("schemas:", ", ".join(row[0] for row in rows))


def ensure_schemas(conn) -> None:
    from src.db import SQL_DIR, execute_script

    execute_script(conn, SQL_DIR / "ddl" / "01_schemas.sql")
    execute_script(conn, SQL_DIR / "ddl" / "02_dq.sql")


if __name__ == "__main__":
    main()
