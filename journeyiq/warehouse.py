"""Optional DuckDB loader for the pipeline's cleaned event table."""

from __future__ import annotations

import argparse
from pathlib import Path


def build_warehouse(input_csv: Path, database: Path) -> None:
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError(
            "DuckDB is optional. Install it with: pip install -e '.[warehouse]'"
        ) from exc

    if not input_csv.exists():
        raise FileNotFoundError(input_csv)
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(database))
    try:
        source = input_csv.resolve().as_posix().replace("'", "''")
        connection.execute(
            "CREATE OR REPLACE TABLE clean_events AS "
            f"SELECT * FROM read_csv_auto('{source}', header = true)"
        )
        connection.execute(
            "CREATE OR REPLACE VIEW event_times AS "
            "SELECT *, TRY_CAST(event_time AS TIMESTAMPTZ) AS event_ts "
            "FROM clean_events"
        )
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Load cleaned events into DuckDB.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=Path("artifacts/journeyiq.duckdb"))
    args = parser.parse_args()
    build_warehouse(args.input, args.database)
    print(f"Loaded {args.input} into {args.database}")


if __name__ == "__main__":
    main()
