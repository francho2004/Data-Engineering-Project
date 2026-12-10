"""Extraction of the Goodreads (UCSD Book Graph) files into data/raw/goodreads."""
from __future__ import annotations

import logging

import requests

from .config import Settings
from .download import download, human_size, remote_size, sha256_of
from .manifest import Manifest, utc_now
from .sources import GOODREADS_FILES, RemoteFile

log = logging.getLogger(__name__)


def select_files(include_optional: bool, only: list[str] | None) -> list[RemoteFile]:
    if only:
        known = {f.name for f in GOODREADS_FILES}
        unknown = sorted(set(only) - known)
        if unknown:
            raise ValueError(f"Unknown Goodreads file(s): {', '.join(unknown)}")
        return [f for f in GOODREADS_FILES if f.name in only]
    return [f for f in GOODREADS_FILES if f.group == "core" or include_optional]


def extract_goodreads(
    settings: Settings,
    session: requests.Session,
    *,
    include_optional: bool = False,
    only: list[str] | None = None,
    force: bool = False,
) -> list[dict]:
    manifest = Manifest(settings.manifest_path)
    files = select_files(include_optional, only)
    results = []

    for f in files:
        url = f.url(settings.goodreads_base_url)
        dest = settings.goodreads_dir / f.name
        key = f"goodreads/{f.name}"
        size = remote_size(session, url, settings.http_timeout_s)

        if not force and dest.exists() and dest.stat().st_size == size:
            info = manifest.get_file(key)
            if info is None:
                info = {"url": url, "path": dest.as_posix(), "bytes": size,
                        "sha256": sha256_of(dest), "downloaded_at": utc_now(), "seconds": 0.0}
                manifest.record_file(key, {**info, "feeds": f.feeds})
            log.info("%-48s up to date (%s)", f.name, human_size(size))
            results.append({**info, "status": "skipped"})
            continue

        log.info("%-48s downloading %s", f.name, human_size(size))
        info = download(session, url, dest, expected_size=size,
                        timeout=settings.http_timeout_s, max_retries=settings.max_retries)
        info["feeds"] = f.feeds
        manifest.record_file(key, info)
        log.info("%-48s done in %.0f s", f.name, info["seconds"])
        results.append({**info, "status": "downloaded"})

    return results
