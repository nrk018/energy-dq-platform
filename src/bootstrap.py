"""Create schemas and empty modelled tables."""

from src.db import apply_sql_files, connect, ddl_paths


def bootstrap(database_url: str | None = None) -> None:
    with connect(database_url) as conn:
        apply_sql_files(conn, ddl_paths())


if __name__ == "__main__":
    bootstrap()
    print("bootstrap ok")
