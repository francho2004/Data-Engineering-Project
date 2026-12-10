"""Streams JSON Lines files into Postgres with COPY (text format), one transaction per table."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Iterable, Iterator

from extract.ids import iter_json_lines

from .sources import RawTable

log = logging.getLogger(__name__)
SCHEMA = "raw"
BUFFER_BYTES = 4 << 20   # send COPY data in 4 MiB chunks
_ESCAPES = str.maketrans({"\\": "\\\\", "\t": "\\t", "\n": "\\n", "\r": "\\r", "\x00": ""})


def copy_value(value, kind: str) -> str:
    """Encodes one value for COPY text format. NULL is \\N; NUL bytes are dropped (Postgres rejects them)."""
    if value is None:
        return "\\N"
    if kind == "jsonb":
        text = json.dumps(value, ensure_ascii=False)
    elif isinstance(value, bool):
        text = "true" if value else "false"
    else:
        text = str(value)
    return text.translate(_ESCAPES)


def copy_lines(records: Iterable[dict], table: RawTable) -> Iterator[str]:
    for rec in records:
        yield "\t".join(copy_value(rec.get(c.key), c.kind) for c in table.columns) + "\n"


def ddl(table: RawTable) -> str:
    columns = ",\n    ".join(f"{c.name} {c.kind}" for c in table.columns)
    return (f"create table if not exists {SCHEMA}.{table.name} (\n    {columns},\n"
            f"    _loaded_at timestamptz not null default now()\n)")


LOG_DDL = f"""
create table if not exists {SCHEMA}._load_log (
    table_name   text        not null,
    source_file  text        not null,
    rows_loaded  bigint      not null,
    seconds      numeric     not null,
    loaded_at    timestamptz not null default now()
)"""


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(f"create schema if not exists {SCHEMA}")
        cur.execute(LOG_DDL)
    conn.commit()


def load_table(conn, table: RawTable, raw_dir: Path) -> dict:
    """Full refresh of one raw table: truncate and COPY inside a single transaction."""
    path = raw_dir / table.path
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run `python -m extract` first")

    started = time.monotonic()
    column_list = ", ".join(c.name for c in table.columns)
    rows = 0
    with conn.cursor() as cur:
        cur.execute(ddl(table))
        cur.execute(f"truncate {SCHEMA}.{table.name}")
        with cur.copy(f"copy {SCHEMA}.{table.name} ({column_list}) from stdin") as copy:
            buffer: list[str] = []
            size = 0
            for line in copy_lines(iter_json_lines(path), table):
                buffer.append(line)
                size += len(line)
                rows += 1
                if size >= BUFFER_BYTES:
                    copy.write("".join(buffer))
                    buffer, size = [], 0
                    if rows % 5_000_000 < 20_000:
                        log.info("  %s: %s rows", table.name, f"{rows:,}")
            if buffer:
                copy.write("".join(buffer))
        seconds = round(time.monotonic() - started, 1)
        cur.execute(f"insert into {SCHEMA}._load_log (table_name, source_file, rows_loaded, seconds) "
                    "values (%s, %s, %s, %s)", (table.name, table.path, rows, seconds))
    conn.commit()
    log.info("%-24s %12s rows  %7.1f s", table.name, f"{rows:,}", seconds)
    return {"table": f"{SCHEMA}.{table.name}", "rows": rows, "seconds": seconds}
