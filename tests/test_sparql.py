import pytest
import requests

from extract.sparql import SparqlClient, SparqlError, SparqlTimeout, flatten
from tests.fakes import FakeResponse, FakeSession, sparql_json


def client(session, sleeps=None, max_retries=3):
    sleeps = sleeps if sleeps is not None else []
    return SparqlClient(session, "https://wd.test/sparql", min_interval=0,
                        max_retries=max_retries, sleep=sleeps.append)


def test_flatten_strips_entity_prefix():
    rows = flatten(__import__("json").loads(sparql_json([{"author": "Q233424", "grAuthorId": "50873"}])))
    assert rows == [{"author": "Q233424", "grAuthorId": "50873"}]


def test_query_retries_on_429_honouring_retry_after():
    sleeps = []
    session = FakeSession([
        FakeResponse(429, b"slow down", headers={"Retry-After": "7"}),
        FakeResponse(200, sparql_json([{"x": "1"}])),
    ])
    result = client(session, sleeps).query("SELECT 1")
    assert flatten(result) == [{"x": "1"}]
    assert sleeps == [7.0]
    assert session.calls[0][2]["data"] == {"query": "SELECT 1"}


def test_query_retries_on_connection_error():
    session = FakeSession([requests.ConnectionError("boom"), FakeResponse(200, sparql_json([]))])
    assert flatten(client(session).query("q")) == []


def test_server_timeout_is_not_retried():
    session = FakeSession([FakeResponse(500, b"java.util.concurrent.TimeoutException")])
    with pytest.raises(SparqlTimeout):
        client(session).query("q")
    assert len(session.calls) == 1


def test_client_error_raises_immediately():
    session = FakeSession([FakeResponse(400, b"syntax error")])
    with pytest.raises(SparqlError, match="HTTP 400"):
        client(session).query("q")


def test_throttle_spaces_requests():
    sleeps, now = [], [100.0]
    session = FakeSession([FakeResponse(200, sparql_json([])), FakeResponse(200, sparql_json([]))])
    c = SparqlClient(session, "u", min_interval=1.0, sleep=sleeps.append, clock=lambda: now[0])
    c.query("a")
    now[0] += 0.25
    c.query("b")
    assert sleeps == [pytest.approx(0.75)]
