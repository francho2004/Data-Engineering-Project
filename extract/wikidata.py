"""Extraction of Wikidata enrichment, driven by the Goodreads IDs present in the books file.

Every SPARQL response is cached as one JSON file per batch under data/raw/wikidata/<dataset>/.
A later run only queries the IDs that no cached batch covers, so the extraction can be
interrupted and resumed, and new Goodreads IDs are loaded incrementally.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

from .ids import GoodreadsIds
from .manifest import utc_now
from .sparql import SparqlClient, SparqlTimeout, flatten

log = logging.getLogger(__name__)
QUERY_DIR = Path(__file__).parent / "queries"
ID_PATTERNS = {
    "literal": re.compile(r"^\d+$"),
    "qid": re.compile(r"^Q\d+$"),
    "name": re.compile(r"^[^\x00-\x1f\x7f]{1,200}$"),   # free text: escaped before use
}


@dataclass(frozen=True)
class Dataset:
    name: str         # folder and output file name
    template: str     # SPARQL file in extract/queries
    id_kind: str      # "literal" (Goodreads numeric ID), "qid" (Wikidata item) or "name" (English label)
    id_var: str       # result variable that holds the queried ID
    batch_size: int


AUTHORS = Dataset("authors", "authors.rq", "literal", "grAuthorId", 200)
WORKS = Dataset("works", "works_by_goodreads_id.rq", "literal", "grWorkId", 200)
EDITIONS = Dataset("editions", "editions.rq", "literal", "grBookId", 400)
WORKS_FROM_EDITIONS = Dataset("works_from_editions", "works_by_qid.rq", "qid", "work", 200)
PUBLISHERS = Dataset("publishers", "publishers.rq", "name", "name", 100)
DATASETS = ("authors", "works", "editions", "publishers")


def sparql_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def valid_ids(ids: Iterable[str], id_kind: str) -> tuple[list[str], list[str]]:
    pattern = ID_PATTERNS[id_kind]
    good, bad = [], []
    for i in ids:
        (good if pattern.match(i) else bad).append(i)
    return good, bad


def render_query(template: str, ids: list[str], id_kind: str) -> str:
    _, bad = valid_ids(ids, id_kind)
    if bad:
        raise ValueError(f"Refusing to build a query with invalid IDs: {bad[:5]}")
    if id_kind == "literal":
        values = " ".join(f'"{i}"' for i in ids)
    elif id_kind == "qid":
        values = " ".join(f"wd:{i}" for i in ids)
    else:
        values = " ".join(f"{sparql_string(i)}@en" for i in ids)
    return template.replace("{{VALUES}}", values)


def chunks(items: list[str], size: int) -> Iterator[list[str]]:
    for start in range(0, len(items), size):
        yield items[start:start + size]


class BatchCache:
    """One JSON file per answered batch: the IDs asked for and the raw SPARQL result."""

    def __init__(self, folder: Path):
        self.folder = folder

    def files(self) -> list[Path]:
        return sorted(self.folder.glob("batch_*.json")) if self.folder.exists() else []

    def queried_ids(self) -> set[str]:
        done: set[str] = set()
        for path in self.files():
            done.update(json.loads(path.read_text(encoding="utf-8"))["ids"])
        return done

    def write(self, ids: list[str], query: str, result: dict, seconds: float) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha1(",".join(ids).encode()).hexdigest()[:16]
        path = self.folder / f"batch_{digest}.json"
        payload = {"ids": ids, "fetched_at": utc_now(), "seconds": round(seconds, 2),
                   "query": query, "result": result}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return path

    def rows(self) -> Iterator[dict]:
        for path in self.files():
            yield from flatten(json.loads(path.read_text(encoding="utf-8"))["result"])


def export_ndjson(rows: Iterable[dict], path: Path) -> int:
    """Writes unique rows as JSON Lines; returns the number of rows written."""
    seen: set[str] = set()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        for row in rows:
            line = json.dumps(row, ensure_ascii=False, sort_keys=True)
            if line not in seen:
                seen.add(line)
                fh.write(line + "\n")
    tmp.replace(path)
    return len(seen)


def run_dataset(ds: Dataset, ids: list[str], client: SparqlClient, out_dir: Path,
                *, limit: int | None = None) -> dict:
    cache = BatchCache(out_dir / ds.name)
    template = (QUERY_DIR / ds.template).read_text(encoding="utf-8")
    ids, skipped = valid_ids(ids, ds.id_kind)
    if skipped:
        log.warning("[%s] %d values cannot be queried and are skipped, e.g. %r", ds.name, len(skipped), skipped[0])
    done = cache.queried_ids()
    pending = [i for i in ids if i not in done]
    if limit is not None:
        pending = pending[:limit]

    n_batches = -(-len(pending) // ds.batch_size)
    log.info("[%s] %d IDs, %d already cached, %d to query in %d batches",
             ds.name, len(ids), len(done), len(pending), n_batches)

    started = time.monotonic()
    failed: list[str] = []
    for k, batch in enumerate(chunks(pending, ds.batch_size), 1):
        failed += _fetch(ds, batch, template, client, cache)
        if k % 10 == 0 or k == n_batches:
            elapsed = time.monotonic() - started
            log.info("[%s] batch %d/%d, %.0f s elapsed, ~%.0f s left",
                     ds.name, k, n_batches, elapsed, elapsed / k * (n_batches - k))

    rows = list(cache.rows())
    n_rows = export_ndjson(rows, out_dir / f"{ds.name}.ndjson")
    asked = set(ids)
    covered = cache.queried_ids() & asked
    matched = {r[ds.id_var] for r in rows if r.get(ds.id_var)} & asked
    summary = {
        "dataset": ds.name,
        "ids_total": len(ids),
        "ids_covered": len(covered),
        "ids_queried_this_run": len(pending),
        "ids_failed": len(failed),
        "ids_matched": len(matched),
        "match_rate": round(len(matched) / len(covered), 4) if covered else 0.0,
        "rows": n_rows,
        "seconds": round(time.monotonic() - started, 1),
    }
    log.info("[%s] matched %d of %d queried IDs (%.1f%%), %d of %d IDs queried so far -> %s.ndjson",
             ds.name, len(matched), len(covered), 100 * summary["match_rate"], len(covered), len(ids), ds.name)
    return summary


def _fetch(ds: Dataset, batch: list[str], template: str, client: SparqlClient, cache: BatchCache) -> list[str]:
    """Queries one batch; on a query timeout the batch is split in halves. Returns the IDs that failed."""
    query = render_query(template, batch, ds.id_kind)
    t0 = time.monotonic()
    try:
        result = client.query(query)
    except SparqlTimeout:
        if len(batch) == 1:
            log.error("[%s] ID %s times out even alone; skipped (it will be retried on the next run)",
                      ds.name, batch[0])
            return batch
        half = len(batch) // 2
        log.warning("[%s] timeout with %d IDs, splitting the batch", ds.name, len(batch))
        return (_fetch(ds, batch[:half], template, client, cache)
                + _fetch(ds, batch[half:], template, client, cache))
    cache.write(batch, query, result, time.monotonic() - t0)
    return []


def work_qids_from_editions(edition_rows: Iterable[dict], known_work_rows: Iterable[dict]) -> list[str]:
    """Work items reached through editions that the P8383 query did not already return."""
    known = {r["work"] for r in known_work_rows if r.get("work")}
    found = {r.get("work") or r["edition"] for r in edition_rows if r.get("edition")}
    return sorted(found - known, key=lambda q: (len(q), q))


def extract_wikidata(ids: GoodreadsIds, client: SparqlClient, out_dir: Path,
                     *, datasets: Iterable[str] = DATASETS, limit: int | None = None) -> list[dict]:
    wanted = set(datasets)
    summaries = []
    if "authors" in wanted:
        summaries.append(run_dataset(AUTHORS, ids.author_ids, client, out_dir, limit=limit))
    if "works" in wanted:
        summaries.append(run_dataset(WORKS, ids.work_ids, client, out_dir, limit=limit))
    if "editions" in wanted:
        summaries.append(run_dataset(EDITIONS, ids.book_ids, client, out_dir, limit=limit))
        qids = work_qids_from_editions(BatchCache(out_dir / EDITIONS.name).rows(),
                                       BatchCache(out_dir / WORKS.name).rows())
        summaries.append(run_dataset(WORKS_FROM_EDITIONS, qids, client, out_dir, limit=limit))
    if "publishers" in wanted:
        summaries.append(run_dataset(PUBLISHERS, ids.publisher_names, client, out_dir, limit=limit))
    return summaries
