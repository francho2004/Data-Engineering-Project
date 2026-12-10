"""Reads the Goodreads books file and collects the IDs that drive the Wikidata extraction."""
from __future__ import annotations

import gzip
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

log = logging.getLogger(__name__)


def iter_json_lines(path: Path) -> Iterator[dict]:
    """Iterates a JSON Lines file, gzip-compressed or not."""
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


@dataclass(frozen=True)
class GoodreadsIds:
    author_ids: list[str]
    work_ids: list[str]
    book_ids: list[str]
    rejected: int  # IDs that are not purely numeric and are left out
    publisher_names: list[str] = field(default_factory=list)


_SPACES = re.compile(r"[\t\n\f\r ]+")


def normalize_name(value: str | None) -> str:
    """Collapses ASCII whitespace and trims. The dbt staging model applies exactly the same rule
    (regexp_replace + trim) so that the names queried here join with the warehouse."""
    return _SPACES.sub(" ", value or "").strip(" ")


def _numeric_sorted(values: set[str]) -> list[str]:
    return sorted(values, key=lambda s: (len(s), s))


def collect_ids(books_path: Path) -> GoodreadsIds:
    authors: set[str] = set()
    works: set[str] = set()
    books: set[str] = set()
    publishers: set[str] = set()
    rejected = 0

    def keep(value: str | None, target: set[str]) -> None:
        nonlocal rejected
        if not value:
            return
        value = value.strip()
        # Only numeric IDs are accepted: they are interpolated into SPARQL queries.
        if value.isdigit():
            target.add(value)
        else:
            rejected += 1

    n = 0
    for n, rec in enumerate(iter_json_lines(books_path), 1):
        keep(rec.get("book_id"), books)
        keep(rec.get("work_id"), works)
        for author in rec.get("authors") or []:
            keep(author.get("author_id"), authors)
        publisher = normalize_name(rec.get("publisher"))
        if publisher:
            publishers.add(publisher)

    log.info("Read %d books: %d authors, %d works, %d editions, %d publishers (%d invalid IDs skipped)",
             n, len(authors), len(works), len(books), len(publishers), rejected)
    return GoodreadsIds(_numeric_sorted(authors), _numeric_sorted(works), _numeric_sorted(books), rejected,
                        sorted(publishers))
