"""Run the analytical queries of Part 4 and benchmark them on the mart.

For every analytics/queries/*.sql file:
  1. one warm-up run, whose rows are saved to analytics/results/<query>.csv;
  2. --runs timed runs (wall clock, rows fetched), reported as median, min and max;
  3. one EXPLAIN (ANALYZE, BUFFERS) run, saved to analytics/results/plans/<query>.txt, from which the
     main plan operations are listed.
The summary table is printed and written to analytics/results/benchmark.md.

    python -m analytics.benchmark                 # all queries, 3 timed runs
    python -m analytics.benchmark --only q03 --runs 5
"""

from __future__ import annotations

import argparse
import csv
import os
import statistics
import time
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
QUERIES = HERE / "queries"
RESULTS = HERE / "results"

# Plan operations worth naming in the report (scans, joins, aggregation strategies, windows, sorts).
KEY_OPS = ("Seq Scan", "Index", "Hash Join", "Merge Join", "Nested Loop", "HashAggregate", "GroupAggregate",
           "MixedAggregate", "WindowAgg", "Sort", "Gather", "Materialize")


def connect() -> psycopg.Connection:
    env = os.environ
    return psycopg.connect(
        host=env.get("PGHOST", "localhost"), port=env.get("PGPORT", "5432"),
        dbname=env.get("PGDATABASE", "books_dw"), user=env.get("PGUSER", "de_user"),
        password=env.get("PGPASSWORD", "de_password"), autocommit=True,
    )


def plan_operations(plan_lines: list[str]) -> str:
    """Distinct key operations of a text plan, in order of first appearance."""
    seen: list[str] = []
    for line in plan_lines:
        if "(cost=" not in line and "(actual" not in line:
            continue  # detail lines (Sort Key, Filter, Buffers...) are not plan nodes
        node = line.strip().lstrip("->").strip()
        for op in KEY_OPS:
            if node.startswith(("Parallel " + op, op)) or (op == "Index" and " Index " in f" {node} "):
                name = node.split("  (")[0].split(" on ")[0].split(" using ")[0]
                if name not in seen:
                    seen.append(name)
                break
    return ", ".join(seen)


def run_query(conn: psycopg.Connection, name: str, sql: str, runs: int, explain: bool) -> dict:
    with conn.cursor() as cur:
        cur.execute(sql)  # warm-up: also the result that is saved
        rows = cur.fetchall()
        header = [d.name for d in cur.description]
    with open(RESULTS / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    times = []
    for _ in range(runs):
        start = time.perf_counter()
        with conn.cursor() as cur:
            cur.execute(sql)
            cur.fetchall()
        times.append(time.perf_counter() - start)

    ops = ""
    if explain:
        with conn.cursor() as cur:
            cur.execute("explain (analyze, buffers) " + sql.rstrip().rstrip(";"))
            plan = [r[0] for r in cur.fetchall()]
        (RESULTS / "plans" / f"{name}.txt").write_text("\n".join(plan) + "\n", encoding="utf-8")
        ops = plan_operations(plan)

    return {"query": name, "rows": len(rows), "median": statistics.median(times),
            "min": min(times), "max": max(times), "ops": ops}


def to_markdown(results: list[dict], runs: int) -> str:
    lines = [
        "# Benchmark of the analytical queries",
        "",
        f"Wall-clock time of {runs} runs after one warm-up run, on PostgreSQL 16 (Docker).",
        "",
        "| Query | Rows | Median (s) | Min (s) | Max (s) | Main plan operations |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for r in results:
        lines.append(f"| {r['query']} | {r['rows']} | {r['median']:.2f} | {r['min']:.2f} | {r['max']:.2f} | {r['ops']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=3, help="timed runs per query (default 3)")
    parser.add_argument("--only", help="run only the queries whose file name starts with this prefix")
    parser.add_argument("--no-explain", action="store_true", help="skip the EXPLAIN ANALYZE run")
    args = parser.parse_args()

    (RESULTS / "plans").mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in QUERIES.glob("*.sql") if not args.only or p.name.startswith(args.only))
    results = []
    with connect() as conn:
        for path in files:
            name = path.stem
            print(f"{name} ...", flush=True)
            r = run_query(conn, name, path.read_text(encoding="utf-8"), args.runs, not args.no_explain)
            print(f"  {r['rows']} rows, median {r['median']:.2f} s", flush=True)
            results.append(r)

    report = to_markdown(results, args.runs)
    print(report)
    if not args.only:
        (RESULTS / "benchmark.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
