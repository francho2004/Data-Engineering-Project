import gzip
import json

from extract.ids import collect_ids


def write_books(path, records):
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
        fh.write("\n")  # trailing blank line must be ignored


def test_collect_ids_dedups_sorts_and_rejects_non_numeric(tmp_path):
    path = tmp_path / "books.json.gz"
    write_books(path, [
        {"book_id": "12182387", "work_id": "285263", "publisher": "  Simon   Pulse ",
         "authors": [{"author_id": "50873", "role": ""}, {"author_id": "232533", "role": "Ubersetzer"}]},
        {"book_id": "9", "work_id": "285263", "publisher": "HarperTeen",
         "authors": [{"author_id": "50873", "role": ""}]},
        {"book_id": "10", "work_id": "", "authors": [{"author_id": "1 OR 1=1", "role": ""}]},
    ])

    ids = collect_ids(path)

    assert ids.book_ids == ["9", "10", "12182387"]
    assert ids.work_ids == ["285263"]
    assert ids.author_ids == ["50873", "232533"]
    assert ids.rejected == 1
    assert ids.publisher_names == ["HarperTeen", "Simon Pulse"]


def test_collect_ids_reads_uncompressed_files(tmp_path):
    path = tmp_path / "books.json"
    path.write_text(json.dumps({"book_id": "1", "work_id": "2", "authors": []}) + "\n", encoding="utf-8")
    ids = collect_ids(path)
    assert ids.book_ids == ["1"] and ids.work_ids == ["2"] and ids.author_ids == []
