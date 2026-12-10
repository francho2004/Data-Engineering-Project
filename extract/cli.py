"""Command line entry point: python -m extract {goodreads,wikidata,all}."""
from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

import requests

from .config import Settings
from .goodreads import extract_goodreads
from .ids import collect_ids
from .manifest import Manifest, utc_now
from .sources import BOOKS_FILE, GOODREADS_FILES
from .sparql import SparqlClient
from .wikidata import DATASETS, extract_wikidata

log = logging.getLogger("extract")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m extract",
                                     description="Extract Goodreads and Wikidata raw data.")
    parser.add_argument("--data-dir", help="Root data folder (default: $DATA_DIR or ./data)")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    gr = sub.add_parser("goodreads", help="Download the Goodreads files")
    _goodreads_args(gr)

    wd = sub.add_parser("wikidata", help="Query Wikidata for the Goodreads IDs in the books file")
    _wikidata_args(wd)

    both = sub.add_parser("all", help="Run goodreads and then wikidata")
    _goodreads_args(both)
    _wikidata_args(both)
    return parser


def _goodreads_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--with-interactions", action="store_true",
                   help="Also download the optional interactions file (1.8 GB)")
    p.add_argument("--only", nargs="+", metavar="FILE", choices=[f.name for f in GOODREADS_FILES],
                   help="Download only these files")
    p.add_argument("--force", action="store_true", help="Download again even if the file is up to date")


def _wikidata_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--books-file", type=Path,
                   help=f"Goodreads books file to read IDs from (default: raw/goodreads/{BOOKS_FILE})")
    p.add_argument("--datasets", nargs="+", choices=DATASETS, default=list(DATASETS))
    p.add_argument("--limit", type=int, help="Query at most N new IDs per dataset (for quick tests)")


def _session(settings: Settings) -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = settings.user_agent
    return session


def run_goodreads(settings: Settings, args) -> list[dict]:
    return extract_goodreads(settings, _session(settings), include_optional=args.with_interactions,
                             only=args.only, force=args.force)


def run_wikidata(settings: Settings, args) -> list[dict]:
    books = args.books_file or settings.goodreads_dir / BOOKS_FILE
    if not books.exists():
        raise SystemExit(f"Books file not found: {books}\nRun `python -m extract goodreads` first "
                         "or pass --books-file.")
    client = SparqlClient(_session(settings), settings.wikidata_endpoint, timeout=settings.http_timeout_s,
                          min_interval=settings.request_interval_s, max_retries=settings.max_retries)
    ids = collect_ids(books)
    return extract_wikidata(ids, client, settings.wikidata_dir, datasets=args.datasets, limit=args.limit)


def print_summary(goodreads: list[dict], wikidata: list[dict]) -> None:
    if goodreads:
        print("\nGoodreads files")
        for f in goodreads:
            print(f"  {Path(f['path']).name:<48} {f['bytes'] / 1e6:>9.1f} MB  {f['status']:<10} {f['seconds']:>7.1f} s")
    if wikidata:
        print("\nWikidata datasets")
        print(f"  {'dataset':<22}{'IDs':>9}{'covered':>9}{'matched':>9}{'rate':>8}{'rows':>9}{'time':>9}")
        for s in wikidata:
            print(f"  {s['dataset']:<22}{s['ids_total']:>9}{s['ids_covered']:>9}{s['ids_matched']:>9}"
                  f"{100 * s['match_rate']:>7.1f}%{s['rows']:>9}{s['seconds']:>8.1f}s")
            if s["ids_failed"]:
                print(f"    {s['ids_failed']} IDs failed and will be retried on the next run")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    settings = Settings.from_env(args.data_dir)
    log.info("Data folder: %s", settings.data_dir)

    started, started_at = time.monotonic(), utc_now()
    goodreads, wikidata = [], []
    if args.command in ("goodreads", "all"):
        goodreads = run_goodreads(settings, args)
    if args.command in ("wikidata", "all"):
        wikidata = run_wikidata(settings, args)

    Manifest(settings.manifest_path).record_run({
        "command": " ".join(sys.argv[1:]) if argv is None else " ".join(argv),
        "started_at": started_at,
        "seconds": round(time.monotonic() - started, 1),
        "goodreads": [{k: f[k] for k in ("path", "bytes", "status", "seconds")} for f in goodreads],
        "wikidata": wikidata,
    })
    print_summary(goodreads, wikidata)
    return 0
