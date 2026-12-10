# Book ratings data mart (Goodreads + Wikidata)

Data Engineering lab assignment, Master in AI and Computational Engineering, University of Zaragoza.
Milestone 2: data capturing, transformation and loading (ELT) into the PostgreSQL star schema of Milestone 1.

## Pipeline

```
 Goodreads (UCSD Book Graph, JSON.gz) ─┐                     ┌─ staging      typed, cleaned views
                                       ├─ extract ─ load ─ raw ┼─ intermediate entity resolution, business rules
 Wikidata (SPARQL, driven by the IDs) ─┘  (Python)  (COPY)    └─ mart         star schema (dbt contracts)
```

| Step | Tool | Code | What it does |
|---|---|---|---|
| Extract | Python (`requests`) | `extract/` | Downloads the Goodreads files (resumable, SHA-256 in a manifest) and queries Wikidata in batches for the Goodreads IDs found in the books file |
| Load | Python (`psycopg` COPY) | `load/` | Copies every raw file, unchanged and as text, into the `raw` schema (one transaction per table) |
| Transform | dbt (`dbt-postgres`) | `warehouse/` | `raw` → `staging` (views) → `intermediate` → `mart` (tables), with data tests |
| Unit tests | pytest | `tests/` | Extraction and load logic, without network or database |

Everything runs in Docker from `src/docker-compose.yml`: one PostgreSQL 16 service and one pipeline image
with three steps.

## How to run

Requirements: Docker Desktop, about 3 GB of disk for the downloads and 15 GB for the database.

```
cd src
copy .env.example .env          # set HOST_DATA_DIR to a folder outside OneDrive
docker compose up -d --wait     # PostgreSQL; src/init creates the schemas
docker compose --profile pipeline build extract
docker compose run --rm extract     # Goodreads files + Wikidata  -> HOST_DATA_DIR/raw
docker compose run --rm load        # raw files -> schema raw
docker compose run --rm transform   # dbt build: models + tests  -> schema mart
docker compose run --rm tests       # unit tests (25)
```

Every step can be re-run. Extraction skips files that are already complete and Wikidata batches that are
already cached, so it resumes where it stopped. Load truncates and reloads each table. dbt rebuilds the
tables.

## Execution times and volumes (measured run)

Laptop with Windows 11 + Docker Desktop (WSL 2), PostgreSQL 16.

| Step | Rows | Time |
|---|---:|---:|
| Extract: Goodreads files (7 files, 2.9 GB compressed) | | 235 s |
| Extract: Wikidata authors (23,393 IDs, 117 batches) | 2,178 | ~15 min |
| Extract: Wikidata publishers (10,246 names, 103 batches) | 1,328 | 14.6 min |
| Load `raw.goodreads_books` | 93,398 | 10.8 s |
| Load `raw.goodreads_authors` | 829,529 | 10.4 s |
| Load `raw.goodreads_works` | 1,521,962 | 28.9 s |
| Load `raw.goodreads_book_genres` | 2,360,655 | 37.4 s |
| Load `raw.goodreads_reviews` | 2,389,900 | 402.2 s |
| Load `raw.goodreads_interactions` | 34,919,254 | 991.3 s |
| Load `raw.wikidata_authors` / `raw.wikidata_publishers` | 2,178 / 1,328 | 0.2 s |
| dbt build (20 models, 13 tests) | | 491 s |

Wikidata is queried at no more than one request per second. During the run it answered several HTTP 429
and 502 errors; the client waited and retried as designed.

Result in the `mart` schema:

| Table | Rows |
|---|---:|
| `fact_book_ratings` | 14,813,783 |
| `dim_book` | 93,399 |
| `dim_author` | 23,394 |
| `dim_publisher` | 10,247 |
| `dim_date` | 10,170 |

Row counts include the "Unknown" member (key -1) of each dimension. The fact table references 568,929 distinct users
through `user_id`.

## Design changes after the Milestone 1 feedback

The star schema (diagram: `docs/star_schema_v3.html`, DDL: `docs/star_schema_ddl.sql`) was revised as the
teachers suggested:

- The fact table has no surrogate key (`rating_key` removed). Its primary key is the grain:
  `(date_key, book_key, user_id)`. This combination is unique in all 14.8 M rows.
- `Dim_User` is removed. The dataset only publishes an anonymised user ID, so `user_id` is stored in the fact
  as a degenerate dimension.
- `is_text_review` is removed, because it is derived from `review_length` (a row has text when
  `review_length > 0`).
- `Dim_Author` has a single key: the Goodreads author ID, `author_id`. The surrogate `author_key` is removed
  and the fact table references the author by `author_id`.

## Schema mapping (source → mart)

| Mart column | Source |
|---|---|
| `fact_book_ratings` grain | `goodreads_interactions`: one row per user-book interaction with a rating (1-5) or a non-empty review. Shelvings with neither are left out. Primary key `(date_key, book_key, user_id)` |
| `rating_score` | `interactions.rating`; 0 means "not rated" and becomes NULL |
| `review_length`, `votes_helpful` | `goodreads_reviews` joined on `review_id`: text length (0 = no text), `n_votes` |
| `date_key` | `interactions.date_added` (calendar day in the user's time zone) |
| `dim_book` | `goodreads_books`; `publication_yr` falls back to the work's original year; `edition_count` = work's `books_count` |
| `primary_genre`, `sub_genre` | `goodreads_book_genres_initial`: the two genres with the most votes |
| `dim_author` | `goodreads_book_authors`; single key `author_id` (Goodreads author ID; -1 = Unknown). The fact uses the book's main author (first listed author without a role) |
| `nationality` | Wikidata P27 of the person whose P2963 is the Goodreads author ID |
| `dim_publisher` | `goodreads_books.publisher` (whitespace normalised) |
| `country` | Wikidata P17 of the publisher, or of its parent organisation (P749) |
| `user_id` (in the fact) | Anonymised `user_id` of the interactions, kept as a degenerate dimension |

## Entity resolution

- **Authors:** exact match on the Goodreads author ID stored in Wikidata (P2963). If several items share the
  same ID, the one with a country wins, then the lowest QID. If an author has several citizenships, the
  first one in alphabetical order is kept. 8.2% of the authors are matched, but they cover 76.0% of the
  ratings, because well-known authors are the most rated.
- **Publishers:** Goodreads has no publisher ID, so the normalised name is matched against the label or
  alias of Wikidata items that are a publishing house, book publisher or imprint (P31/P279*). The class
  filter avoids false matches such as places with the same name. 10.6% of the publishers are matched,
  covering 46.9% of the ratings.
- **Unresolved lookups** point to the "Unknown" member (key -1) of the dimension, so no fact is lost.
  1,766,929 ratings (11.9%) are of books without a publisher in Goodreads.

## Data quality

- **In the database.** dbt model contracts create the mart tables with the Milestone 1 DDL: types, primary
  keys, unique, not null and check constraints. Foreign keys are added after the bulk insert and validated
  in one pass.
- **dbt data tests.** Every intermediate table has `unique` and `not_null` tests on its key. A custom test
  checks that the fact table keeps every source rating.
- **Cleaning rules in staging.**
  - Empty strings become NULL.
  - Malformed numbers and dates become NULL instead of failing the build.
  - 226 reviews with a negative vote count (down to -3) are set to 0.
