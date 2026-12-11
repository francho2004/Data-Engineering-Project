"""Summarise the last `dbt test` run as a Markdown table, grouped by quality dimension.

Reads warehouse/target/run_results.json and manifest.json (written by dbt) and prints one row per test:
type (tag), model, test, status, failing rows and seconds. With --output the table is also saved to a file.

    python warehouse/quality_report.py --output docs/data_quality_report.md
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

TARGET = Path(__file__).resolve().parent / "target"
ORDER = ["integrity", "domain", "volume", "currency"]


def load_results(target: Path) -> list[dict]:
    run = json.loads((target / "run_results.json").read_text(encoding="utf-8"))
    nodes = json.loads((target / "manifest.json").read_text(encoding="utf-8"))["nodes"]
    rows = []
    for r in run["results"]:
        node = nodes.get(r["unique_id"], {})
        tags = [t for t in node.get("tags", []) if t in ORDER]
        meta = node.get("test_metadata") or {}
        model = node.get("attached_node") or ""
        rows.append({
            "type": tags[0] if tags else "other",
            "model": model.split(".")[-1] if model else "(several)",
            "column": node.get("column_name") or "",
            "test": meta.get("name") or node.get("name", r["unique_id"]),
            "status": r["status"],
            "failures": r.get("failures") or 0,
            "seconds": round(r.get("execution_time") or 0, 1),
        })
    rows.sort(key=lambda x: (ORDER.index(x["type"]) if x["type"] in ORDER else 99, x["model"], x["test"]))
    return rows


def to_markdown(rows: list[dict]) -> str:
    counts = Counter(r["status"] for r in rows)
    lines = [
        "# Data quality report",
        "",
        "Generated from the last `dbt test` run. "
        + ", ".join(f"{n} {s}" for s, n in sorted(counts.items())) + f", {len(rows)} tests in total.",
        "",
        "| Type | Model | Column | Test | Status | Failing rows | Seconds |",
        "|---|---|---|---|---|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {r['type']} | {r['model']} | {r['column']} | {r['test']} | {r['status']} "
                     f"| {r['failures']:,} | {r['seconds']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", type=Path, default=TARGET, help="dbt target folder")
    parser.add_argument("--output", type=Path, help="also write the Markdown table to this file")
    args = parser.parse_args()
    report = to_markdown(load_results(args.target))
    print(report)
    if args.output:
        args.output.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
