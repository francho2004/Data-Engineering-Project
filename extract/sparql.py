"""Small, polite client for the Wikidata Query Service."""
from __future__ import annotations

import logging
import time
from typing import Callable

import requests

log = logging.getLogger(__name__)
ENTITY_PREFIX = "http://www.wikidata.org/entity/"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class SparqlError(RuntimeError):
    pass


class SparqlTimeout(SparqlError):
    """The query hit the server's 60 s limit; retrying the same query will not help."""


class SparqlClient:
    def __init__(
        self,
        session: requests.Session,
        endpoint: str,
        *,
        timeout: float = 120.0,
        min_interval: float = 1.0,
        max_retries: int = 5,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.session = session
        self.endpoint = endpoint
        self.timeout = timeout
        self.min_interval = min_interval
        self.max_retries = max_retries
        self._sleep = sleep
        self._clock = clock
        self._last_request = float("-inf")

    def query(self, sparql: str) -> dict:
        for attempt in range(1, self.max_retries + 1):
            self._throttle()
            try:
                resp = self.session.post(
                    self.endpoint,
                    data={"query": sparql},
                    headers={"Accept": "application/sparql-results+json"},
                    timeout=self.timeout,
                )
            except requests.Timeout as exc:
                raise SparqlTimeout(f"client timeout after {self.timeout} s") from exc
            except requests.RequestException as exc:
                self._backoff(attempt, None, str(exc))
                continue
            finally:
                self._last_request = self._clock()

            if resp.status_code == 200:
                return resp.json()
            if "TimeoutException" in resp.text:
                raise SparqlTimeout("server-side query timeout")
            if resp.status_code in RETRYABLE_STATUS:
                self._backoff(attempt, resp.headers.get("Retry-After"), f"HTTP {resp.status_code}")
                continue
            raise SparqlError(f"HTTP {resp.status_code}: {resp.text[:300]}")
        raise SparqlError(f"gave up after {self.max_retries} attempts")

    def _throttle(self) -> None:
        wait = self._last_request + self.min_interval - self._clock()
        if wait > 0:
            self._sleep(wait)

    def _backoff(self, attempt: int, retry_after: str | None, reason: str) -> None:
        if attempt == self.max_retries:
            return
        try:
            wait = float(retry_after) if retry_after else 0.0
        except ValueError:
            wait = 0.0
        wait = max(wait, min(2 ** attempt, 60))
        log.warning("Wikidata: %s, retrying in %.0f s (attempt %d/%d)", reason, wait, attempt, self.max_retries)
        self._sleep(wait)


def flatten(result: dict) -> list[dict]:
    """Converts SPARQL JSON results into flat dicts; entity URIs become bare QIDs."""
    rows = []
    for binding in result.get("results", {}).get("bindings", []):
        row = {}
        for var, cell in binding.items():
            value = cell.get("value", "")
            if cell.get("type") == "uri" and value.startswith(ENTITY_PREFIX):
                value = value[len(ENTITY_PREFIX):]
            row[var] = value
        rows.append(row)
    return rows
