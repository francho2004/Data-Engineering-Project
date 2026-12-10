"""Declarative mapping from raw files (written by `python -m extract`) to tables in the Postgres `raw` schema.

Raw tables keep the source values as text (or jsonb for nested fields): typing and cleaning happen
later in dbt, so a malformed value never makes the load fail and can be inspected in SQL.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    name: str            # column in Postgres
    key: str             # key in the JSON record
    kind: str = "text"   # "text" or "jsonb"


@dataclass(frozen=True)
class RawTable:
    name: str
    path: str            # relative to the raw data folder
    columns: tuple[Column, ...]


def cols(*names: str, jsonb: tuple[str, ...] = (), rename: dict[str, str] | None = None) -> tuple[Column, ...]:
    rename = rename or {}
    return tuple(Column(rename.get(n, n), n, "jsonb" if n in jsonb else "text") for n in names)


RAW_TABLES: tuple[RawTable, ...] = (
    RawTable("goodreads_books", "goodreads/goodreads_books_young_adult.json.gz",
             cols("book_id", "work_id", "isbn", "isbn13", "title", "num_pages", "publication_year",
                  "language_code", "publisher", "authors", jsonb=("authors",))),
    RawTable("goodreads_authors", "goodreads/goodreads_book_authors.json.gz",
             cols("author_id", "name", "average_rating", "ratings_count")),
    RawTable("goodreads_works", "goodreads/goodreads_book_works.json.gz",
             cols("work_id", "books_count", "original_publication_year", "original_title")),
    RawTable("goodreads_book_genres", "goodreads/goodreads_book_genres_initial.json.gz",
             cols("book_id", "genres", jsonb=("genres",))),
    RawTable("goodreads_reviews", "goodreads/goodreads_reviews_young_adult.json.gz",
             cols("review_id", "user_id", "book_id", "rating", "review_text", "n_votes", "n_comments",
                  "date_added", "date_updated", "read_at", "started_at")),
    RawTable("goodreads_interactions", "goodreads/goodreads_interactions_young_adult.json.gz",
             cols("review_id", "user_id", "book_id", "is_read", "rating",
                  "date_added", "date_updated", "read_at", "started_at")),
    RawTable("wikidata_authors", "wikidata/authors.ndjson",
             cols("grAuthorId", "author", "name", "gender", "birthDate", "deathDate", "countries", "numAwards",
                  rename={"grAuthorId": "gr_author_id", "author": "author_qid", "birthDate": "birth_date",
                          "deathDate": "death_date", "numAwards": "num_awards"})),
    RawTable("wikidata_publishers", "wikidata/publishers.ndjson",
             cols("name", "publisher", "label", "countries", "parentCountries",
                  rename={"name": "publisher_name", "publisher": "publisher_qid",
                          "parentCountries": "parent_countries"})),
)
