from extract.ids import iter_json_lines
from load.loader import copy_lines, copy_value, ddl
from load.sources import RAW_TABLES, RawTable, cols


def test_copy_value_escapes_text_format():
    assert copy_value(None, "text") == "\\N"
    assert copy_value("a\tb\nc\\d\re", "text") == "a\\tb\\nc\\\\d\\re"
    assert copy_value("nul\x00byte", "text") == "nulbyte"
    assert copy_value(True, "text") == "true"
    assert copy_value(5, "text") == "5"
    assert copy_value([{"author_id": "1", "role": ""}], "jsonb") == '[{"author_id": "1", "role": ""}]'


def test_copy_lines_follow_column_order_and_missing_keys_are_null():
    table = RawTable("t", "x", cols("b", "a", "authors", jsonb=("authors",)))
    lines = list(copy_lines([{"a": "1", "authors": []}], table))
    assert lines == ["\\N\t1\t[]\n"]


def test_ddl_uses_renamed_columns():
    wd = next(t for t in RAW_TABLES if t.name == "wikidata_authors")
    sql = ddl(wd)
    assert "gr_author_id text" in sql and "grAuthorId" not in sql and "_loaded_at" in sql


def test_every_raw_table_maps_unique_columns():
    for t in RAW_TABLES:
        names = [c.name for c in t.columns]
        assert len(names) == len(set(names)), t.name


def test_iter_json_lines_round_trip(tmp_path):
    p = tmp_path / "x.ndjson"
    p.write_text('{"a": "1"}\n\n{"a": "2"}\n', encoding="utf-8")
    assert [r["a"] for r in iter_json_lines(p)] == ["1", "2"]
