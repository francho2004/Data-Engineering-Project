"""Catalogue of the Goodreads (UCSD Book Graph) files used by the data mart."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RemoteFile:
    name: str
    subdir: str          # "" for the complete dataset, "byGenre" for the genre subsets
    group: str           # "core" is always downloaded, "optional" only on request
    feeds: str           # target table(s) in the star schema

    def url(self, base_url: str) -> str:
        prefix = f"{self.subdir}/" if self.subdir else ""
        return f"{base_url}/{prefix}{self.name}"


GOODREADS_FILES: tuple[RemoteFile, ...] = (
    RemoteFile("goodreads_books_young_adult.json.gz", "byGenre", "core", "dim_book, bridge_book_author"),
    RemoteFile("goodreads_reviews_young_adult.json.gz", "byGenre", "core", "fact_review, dim_user, dim_date"),
    RemoteFile("goodreads_book_authors.json.gz", "", "core", "dim_author"),
    RemoteFile("goodreads_book_works.json.gz", "", "core", "dim_book (original publication year)"),
    RemoteFile("goodreads_book_series.json.gz", "", "core", "dim_book (series name)"),
    RemoteFile("goodreads_book_genres_initial.json.gz", "", "core", "dim_genre, bridge_book_genre"),
    RemoteFile("goodreads_interactions_young_adult.json.gz", "byGenre", "optional", "fact_interaction (optional)"),
)

BOOKS_FILE = GOODREADS_FILES[0].name
