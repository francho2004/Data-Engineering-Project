-- Star schema of the book ratings data mart (PostgreSQL 16), revised after the Milestone 1 feedback:
--   * the fact table has no surrogate key: its primary key is the grain (date_key, book_key, user_id);
--   * Dim_User is removed: user_id is a degenerate dimension stored in the fact table;
--   * is_text_review is removed: a row has review text when review_length > 0;
--   * Dim_Author has a single key: the Goodreads author ID (author_id).
-- dbt creates these tables from the contracts in warehouse/models/marts/_marts.yml;
-- this script is the equivalent DDL, kept for the report and for manual checks.
-- Every dimension has an "Unknown" member with key -1.

create schema if not exists mart;

create table mart.dim_date (
    date_key       integer  primary key,      -- YYYYMMDD, -1 = unknown
    full_date      date     unique,
    year           smallint,
    quarter        smallint check (quarter between 1 and 4),
    month          smallint check (month between 1 and 12),
    day_of_week    text
);

create table mart.dim_book (
    book_key       bigint   primary key,
    book_id        bigint   unique,           -- Goodreads book ID (natural key)
    isbn13         text,
    isbn10         text,
    title          text,
    publication_yr smallint,
    page_count     integer  check (page_count >= 0),
    edition_count  integer  check (edition_count >= 0),
    language_code  text,
    primary_genre  text,
    sub_genre      text
);

create table mart.dim_author (
    author_id      bigint   primary key,      -- Goodreads author ID, -1 = unknown
    author_name    text,
    nationality    text                       -- Wikidata P27
);

create table mart.dim_publisher (
    publisher_key  bigint   primary key,
    publisher_name text     not null unique,  -- natural key
    country        text                       -- Wikidata P17 / parent P749
);

create table mart.fact_book_ratings (
    date_key       integer  not null,
    book_key       bigint   not null,
    user_id        text     not null,         -- degenerate dimension (anonymised Goodreads ID)
    author_id      bigint   not null,         -- book's main author
    publisher_key  bigint   not null,
    rating_score   smallint check (rating_score between 1 and 5),   -- NULL: review without stars
    review_length  integer  not null check (review_length >= 0),    -- 0: no review text
    votes_helpful  integer  not null check (votes_helpful >= 0),
    constraint fact_book_ratings_pk primary key (date_key, book_key, user_id),
    constraint fact_book_ratings_has_content check (rating_score is not null or review_length > 0)
);

create index on mart.fact_book_ratings (book_key);
create index on mart.fact_book_ratings (author_id);
create index on mart.fact_book_ratings (publisher_key);
create index on mart.fact_book_ratings (user_id);

-- After the bulk insert: declared NOT VALID, then validated in one pass per key.
alter table mart.fact_book_ratings
    add constraint fact_book_ratings_date_key_fk      foreign key (date_key)      references mart.dim_date (date_key)           not valid,
    add constraint fact_book_ratings_book_key_fk      foreign key (book_key)      references mart.dim_book (book_key)           not valid,
    add constraint fact_book_ratings_author_id_fk     foreign key (author_id)     references mart.dim_author (author_id)        not valid,
    add constraint fact_book_ratings_publisher_key_fk foreign key (publisher_key) references mart.dim_publisher (publisher_key) not valid;

alter table mart.fact_book_ratings validate constraint fact_book_ratings_date_key_fk;
alter table mart.fact_book_ratings validate constraint fact_book_ratings_book_key_fk;
alter table mart.fact_book_ratings validate constraint fact_book_ratings_author_id_fk;
alter table mart.fact_book_ratings validate constraint fact_book_ratings_publisher_key_fk;
