"""python -m reverse_etl: sync reporting.rpt_book_summary (warehouse) into book_insights (operational DB).

The sync is idempotent and incremental:
  1. the source rows are read from the warehouse and copied into a temporary table of the target;
  2. one INSERT ... ON CONFLICT (book_id) DO UPDATE writes new books and changed values only
     (rows whose values are all equal are skipped, so their updated_at keeps its value);
  3. books that are no longer in the source are deleted;
  4. the counts are recorded in sync_runs, all in one transaction.
Running it twice in a row reports every row as unchanged the second time.
"""

from __future__ import annotations

import argparse
import logging
import os
from datetime import datetime, timezone

import psycopg

log = logging.getLogger("reverse_etl")

# Columns written to book_insights, in order; book_id is the key.
COLUMNS = ["book_id", "title", "author_name", "primary_genre", "n_ratings",
           "avg_rating", "weighted_rating", "rank_in_genre", "is_recommended"]
KEY = "book_id"


def source_query(top_n: int) -> str:
    """Insights read from the warehouse: every rated book, flagged when in the top N of its genre."""
    return f"""
        select book_id, title, author_name, primary_genre, n_ratings,
               avg_rating, weighted_rating, rank_in_genre,
               coalesce(rank_in_genre <= {int(top_n)}, false) as is_recommended
        from reporting.rpt_book_summary
        where n_ratings > 0
        order by book_id
    """


def upsert_sql(table: str, staging: str, columns: list[str], key: str) -> str:
    """INSERT ... ON CONFLICT that only touches rows whose values changed.

    RETURNING (xmax = 0) is true for inserted rows and false for updated ones (PostgreSQL sets xmax
    on the old version of an updated row), so the caller can count both.
    """
    cols = ", ".join(columns)
    non_key = [c for c in columns if c != key]
    assignments = ", ".join(f"{c} = excluded.{c}" for c in non_key) + ", updated_at = now()"
    changed = (f"({', '.join(f'{table}.{c}' for c in non_key)}) is distinct from "
               f"({', '.join(f'excluded.{c}' for c in non_key)})")
    return (f"insert into {table} ({cols}) select {cols} from {staging} "
            f"on conflict ({key}) do update set {assignments} where {changed} "
            f"returning (xmax = 0) as inserted")


def conninfo(prefix: str, defaults: dict[str, str]) -> str:
    env = os.environ
    return psycopg.conninfo.make_conninfo(**{k: env.get(f"{prefix}{k.upper()}", v) for k, v in defaults.items()})


WAREHOUSE = {"host": "localhost", "port": "5432", "user": "de_user", "password": "de_password", "dbname": "books_dw"}
APP = {"host": "localhost", "port": "5433", "user": "app_user", "password": "app_password", "dbname": "bookshop"}


def sync(warehouse: psycopg.Connection, app: psycopg.Connection, top_n: int) -> dict[str, int]:
    started = datetime.now(timezone.utc)
    with warehouse.cursor() as cur:
        cur.execute(source_query(top_n))
        rows = cur.fetchall()
    log.info("Read %s books from the warehouse", f"{len(rows):,}")

    with app.transaction(), app.cursor() as cur:
        cur.execute("create temp table stage_book_insights (like book_insights including defaults) on commit drop")
        with cur.copy(f"copy stage_book_insights ({', '.join(COLUMNS)}) from stdin") as copy:
            for row in rows:
                copy.write_row(row)
        cur.execute(upsert_sql("book_insights", "stage_book_insights", COLUMNS, KEY))
        flags = [r[0] for r in cur.fetchall()]
        inserted = sum(flags)
        updated = len(flags) - inserted
        cur.execute(f"delete from book_insights t where not exists "
                    f"(select 1 from stage_book_insights s where s.{KEY} = t.{KEY})")
        deleted = cur.rowcount
        stats = {"source_rows": len(rows), "inserted": inserted, "updated": updated, "deleted": deleted,
                 "unchanged": len(rows) - inserted - updated}
        cur.execute("insert into sync_runs (started_at, finished_at, source_rows, inserted, updated, deleted, unchanged) "
                    "values (%s, clock_timestamp(), %s, %s, %s, %s, %s)",
                    (started, stats["source_rows"], inserted, updated, deleted, stats["unchanged"]))
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m reverse_etl", description=__doc__.splitlines()[0])
    parser.add_argument("--top-n", type=int, default=50, help="books per genre flagged as recommended (default 50)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    with psycopg.connect(conninfo("PG", WAREHOUSE)) as warehouse, \
         psycopg.connect(conninfo("APP_PG", APP)) as app:
        stats = sync(warehouse, app, args.top_n)
    log.info("Synced: %s", ", ".join(f"{k} {v:,}" for k, v in stats.items()))
    return 0
