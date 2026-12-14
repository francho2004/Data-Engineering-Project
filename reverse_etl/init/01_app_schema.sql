-- Schema of the operational database of a book catalogue application (bookshop_app_db).
-- The Reverse ETL (python -m reverse_etl) keeps book_insights in sync with the data warehouse;
-- sync_runs records every run. The application only reads these tables.

create table book_insights (
    book_id          bigint       primary key,           -- Goodreads book ID, the application's key
    title            text         not null,
    author_name      text,
    primary_genre    text         not null,
    n_ratings        integer      not null check (n_ratings >= 0),
    avg_rating       numeric(4,3) check (avg_rating between 1 and 5),
    weighted_rating  numeric(4,3) check (weighted_rating between 1 and 5),
    rank_in_genre    integer      check (rank_in_genre >= 1),
    is_recommended   boolean      not null default false, -- top N of its genre by weighted rating
    updated_at       timestamptz  not null default now()
);

create index book_insights_recommended_idx on book_insights (primary_genre, rank_in_genre) where is_recommended;

create table sync_runs (
    run_id        bigint       generated always as identity primary key,
    started_at    timestamptz  not null,
    finished_at   timestamptz  not null,
    source_rows   integer      not null,
    inserted      integer      not null,
    updated       integer      not null,
    deleted       integer      not null,
    unchanged     integer      not null
);

comment on table book_insights is 'Per-book rating insights computed in the data warehouse (reporting.rpt_book_summary).';
comment on table sync_runs is 'One row per Reverse ETL run: how many rows were inserted, updated, deleted or left unchanged.';
