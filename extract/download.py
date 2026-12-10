"""Resumable HTTP download with size verification and SHA-256 checksum."""
from __future__ import annotations

import hashlib
import logging
import time
from pathlib import Path
from typing import Callable

import requests

from .manifest import utc_now

log = logging.getLogger(__name__)
CHUNK_SIZE = 1 << 20  # 1 MiB


class DownloadError(RuntimeError):
    pass


def human_size(n: int | None) -> str:
    if n is None:
        return "unknown size"
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def remote_size(session: requests.Session, url: str, timeout: float) -> int | None:
    resp = session.head(url, allow_redirects=True, timeout=timeout)
    resp.raise_for_status()
    length = resp.headers.get("Content-Length")
    return int(length) if length else None


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def download(
    session: requests.Session,
    url: str,
    dest: Path,
    *,
    expected_size: int | None,
    timeout: float,
    max_retries: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Download ``url`` to ``dest``.

    Data is written to ``dest.part`` and resumed with an HTTP Range request after a
    network failure. The file is only renamed to ``dest`` once its size matches.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    started = time.monotonic()

    for attempt in range(1, max_retries + 1):
        offset = part.stat().st_size if part.exists() else 0
        if expected_size is not None and offset > expected_size:
            part.unlink()
            offset = 0
        if expected_size is not None and offset == expected_size:
            break
        try:
            _stream_to(session, url, part, offset, expected_size, timeout)
        except requests.RequestException as exc:
            log.warning("%s: attempt %d/%d failed (%s)", dest.name, attempt, max_retries, exc)
        else:
            if expected_size is None or part.stat().st_size == expected_size:
                break
            log.warning("%s: connection closed early, resuming", dest.name)
        if attempt < max_retries:
            sleep(min(2 ** attempt, 60))

    final_size = part.stat().st_size if part.exists() else 0
    if expected_size is not None and final_size != expected_size:
        raise DownloadError(f"{dest.name}: got {final_size} bytes, expected {expected_size}")

    part.replace(dest)
    return {
        "url": url,
        "path": dest.as_posix(),
        "bytes": final_size,
        "sha256": sha256_of(dest),
        "downloaded_at": utc_now(),
        "seconds": round(time.monotonic() - started, 1),
    }


def _stream_to(session, url, part: Path, offset: int, total: int | None, timeout: float) -> None:
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    with session.get(url, headers=headers, stream=True, timeout=timeout) as resp:
        resp.raise_for_status()
        if offset and resp.status_code != 206:
            log.info("%s: server ignored the Range header, restarting from 0", part.name)
            offset = 0
        mode = "ab" if offset else "wb"
        written = offset
        next_report = 0.1
        with open(part, mode) as fh:
            for chunk in resp.iter_content(CHUNK_SIZE):
                fh.write(chunk)
                written += len(chunk)
                if total and written / total >= next_report:
                    log.info("  %s: %3.0f%% (%s)", part.name[:-5], 100 * written / total, human_size(written))
                    next_report += 0.1
