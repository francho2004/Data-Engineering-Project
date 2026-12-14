from reverse_etl.sync import COLUMNS, KEY, source_query, upsert_sql


def test_upsert_only_updates_changed_rows_and_reports_inserts():
    sql = upsert_sql("book_insights", "stage", ["book_id", "title", "n_ratings"], "book_id")
    assert "on conflict (book_id) do update set title = excluded.title, n_ratings = excluded.n_ratings" in sql
    assert "where (book_insights.title, book_insights.n_ratings) is distinct from (excluded.title, excluded.n_ratings)" in sql
    assert sql.endswith("returning (xmax = 0) as inserted")
    assert "book_id = excluded.book_id" not in sql  # the key is never overwritten


def test_source_query_reads_every_written_column():
    sql = source_query(50)
    for column in COLUMNS:
        assert column in sql
    assert "rank_in_genre <= 50" in sql and KEY == "book_id"
