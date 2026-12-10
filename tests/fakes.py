"""Minimal stand-ins for requests.Session used by the tests (no network access)."""
from __future__ import annotations

import json

import requests


class FakeResponse:
    def __init__(self, status=200, body=b"", headers=None, chunks=None, fail_after=None):
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self._chunks = chunks
        self._fail_after = fail_after

    @property
    def text(self):
        return self._body.decode() if isinstance(self._body, bytes) else self._body

    def json(self):
        return json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, _size):
        for i, chunk in enumerate(self._chunks or [self._body]):
            if self._fail_after is not None and i >= self._fail_after:
                raise requests.ConnectionError("connection reset")
            yield chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSession:
    """Returns queued responses in order and records every call."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def _next(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def get(self, url, **kwargs):
        return self._next("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self._next("POST", url, **kwargs)

    def head(self, url, **kwargs):
        return self._next("HEAD", url, **kwargs)


def sparql_json(rows: list[dict]) -> bytes:
    """Builds a SPARQL JSON result; values starting with Q are typed as entity URIs."""
    bindings = []
    for row in rows:
        b = {}
        for k, v in row.items():
            if v.startswith("Q"):
                b[k] = {"type": "uri", "value": "http://www.wikidata.org/entity/" + v}
            else:
                b[k] = {"type": "literal", "value": v}
        bindings.append(b)
    return json.dumps({"head": {"vars": []}, "results": {"bindings": bindings}}).encode()
