import json
import re

import pytest

from extract.ids import GoodreadsIds
from extract.sparql import SparqlTimeout
from extract.wikidata import (AUTHORS, QUERY_DIR, BatchCache, extract_wikidata, render_query,
                              run_dataset, work_qids_from_editions)
from tests.fakes import sparql_json


class FakeClient:
    """Answers each query from a lookup of ID -> rows; can simulate timeouts for large batches."""

    def __init__(self, rows_by_id, var, timeout_above=None):
        self.rows_by_id = rows_by_id
        self.var = var
        self.timeout_above = timeout_above
        self.queries = []

    def query(self, q):
        self.queries.append(q)
        ids = re.findall(r'"(\d+)"|wd:(Q\d+)', q.split("VALUES", 1)[1].split("}", 1)[0])
        ids = [a or b for a, b in ids]
        if self.timeout_above and len(ids) > self.timeout_above:
            raise SparqlTimeout("too big")
        rows = [r for i in ids for r in self.rows_by_id.get(i, [])]
        return json.loads(sparql_json(rows))


def test_render_query_rejects_injection():
    with pytest.raises(ValueError):
        render_query("VALUES ?x { {{VALUES}} }", ['1" } DELETE {'], "literal")
    assert render_query("{{VALUES}}", ["Q1", "Q2"], "qid") == "wd:Q1 wd:Q2"


def test_render_query_escapes_publisher_names():
    q = render_query("{{VALUES}}", ['Simon & Schuster', 'Say "Hi" \\ Books'], "name")
    assert q == '"Simon & Schuster"@en "Say \\"Hi\\" \\\\ Books"@en'


def test_run_dataset_skips_unqueryable_names(tmp_path):
    from extract.wikidata import PUBLISHERS
    client = FakeClient({}, "name")
    summary = run_dataset(PUBLISHERS, ["Penguin", "bad\nname"], client, tmp_path)
    assert summary["ids_total"] == 1 and "bad" not in client.queries[0]


def test_all_query_templates_have_placeholder():
    for path in QUERY_DIR.glob("*.rq"):
        assert "{{VALUES}}" in path.read_text(encoding="utf-8"), path.name


def test_run_dataset_caches_and_only_queries_new_ids(tmp_path):
    rows = {"1": [{"grAuthorId": "1", "author": "Q10"}], "3": [{"grAuthorId": "3", "author": "Q30"}]}
    client = FakeClient(rows, "grAuthorId")

    first = run_dataset(AUTHORS, ["1", "2", "3"], client, tmp_path)
    assert first["ids_queried_this_run"] == 3 and first["ids_matched"] == 2
    assert first["match_rate"] == pytest.approx(0.6667)

    second = run_dataset(AUTHORS, ["1", "2", "3", "4"], client, tmp_path)
    assert second["ids_queried_this_run"] == 1          # only the new ID
    assert second["ids_covered"] == 4 and second["match_rate"] == 0.5
    assert '"4"' in client.queries[-1] and '"1"' not in client.queries[-1]

    lines = (tmp_path / "authors.ndjson").read_text(encoding="utf-8").splitlines()
    assert sorted(json.loads(l)["author"] for l in lines) == ["Q10", "Q30"]


def test_run_dataset_splits_batches_on_timeout(tmp_path):
    rows = {str(i): [{"grAuthorId": str(i), "author": f"Q{i}"}] for i in range(1, 9)}
    client = FakeClient(rows, "grAuthorId", timeout_above=2)

    summary = run_dataset(AUTHORS, [str(i) for i in range(1, 9)], client, tmp_path)

    assert summary["ids_matched"] == 8 and summary["ids_failed"] == 0
    assert BatchCache(tmp_path / "authors").queried_ids() == {str(i) for i in range(1, 9)}


def test_work_qids_from_editions_skips_known_works():
    editions = [{"grBookId": "1", "edition": "Q100", "work": "Q5"},
                {"grBookId": "2", "edition": "Q6"},                  # item is itself the work
                {"grBookId": "3", "edition": "Q101", "work": "Q7"}]
    works = [{"grWorkId": "9", "work": "Q7"}]
    assert work_qids_from_editions(editions, works) == ["Q5", "Q6"]


def test_extract_wikidata_end_to_end(tmp_path):
    rows = {
        "50873": [{"grAuthorId": "50873", "author": "Q233424", "name": "L. J. Smith"}],
        "285263": [{"grWorkId": "285263", "work": "Q900"}],
        "12182387": [{"grBookId": "12182387", "edition": "Q901", "work": "Q902"}],
        "Q902": [{"work": "Q902", "title": "The Passion"}],
    }
    ids = GoodreadsIds(["50873"], ["285263"], ["12182387"], 0)

    summaries = extract_wikidata(ids, FakeClient(rows, None), tmp_path,
                                 datasets=("authors", "works", "editions"))

    assert [s["dataset"] for s in summaries] == ["authors", "works", "editions", "works_from_editions"]
    assert all(s["match_rate"] == 1.0 for s in summaries)
    for name in ("authors", "works", "editions", "works_from_editions"):
        assert (tmp_path / f"{name}.ndjson").exists()
