"""python -m load: copies the raw files into the Postgres `raw` schema."""
from __future__ import annotations

import argparse
import logging
import os
import time
from pathlib import Path

import psycopg

from .loader import ensure_schema, load_table
from .sources import RAW_TABLES

log = logging.getLogger("load")


def conninfo() -> str:
    """Connection settings follow the libpq variables; defaults match src/docker-compose.yml."""
    env = os.environ
    return psycopg.conninfo.make_conninfo(
        host=env.get("PGHOST", "localhost"),
        port=env.get("PGPORT", "5432"),
        user=env.get("PGUSER", "de_user"),
        password=env.get("PGPASSWORD", "de_password"),
        dbname=env.get("PGDATABASE", "books_dw"),
    )


def main(argv: list[str] | None = None) -> int:
    names = [t.name for t in RAW_TABLES]
    parser = argparse.ArgumentParser(prog="python -m load", description="Load raw files into Postgres.")
    parser.add_argument("--data-dir", help="Root data folder (default: $DATA_DIR or ./data)")
    parser.add_argument("--tables", nargs="+", choices=names, default=names, help="Tables to (re)load")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    raw_dir = Path(args.data_dir or os.environ.get("DATA_DIR", "data")).resolve() / "raw"
    log.info("Raw folder: %s", raw_dir)
    started = time.monotonic()
    results = []
    with psycopg.connect(conninfo()) as conn:
        ensure_schema(conn)
        for table in RAW_TABLES:
            if table.name in args.tables:
                results.append(load_table(conn, table, raw_dir))

    print(f"\n{'table':<30}{'rows':>14}{'seconds':>10}")
    for r in results:
        print(f"{r['table']:<30}{r['rows']:>14,}{r['seconds']:>10.1f}")
    print(f"{'total':<30}{sum(r['rows'] for r in results):>14,}{time.monotonic() - started:>10.1f}")
    return 0
