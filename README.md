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

## Editions, works and missing values

- **Editions and works.** Goodreads gives every edition its own `book_id` (*The Hunger Games* has 126 rated
  editions). `dim_book` keeps one row per edition, because that is what a reader rates, and carries the
  `work_id` that groups the editions of one book. `reporting.rpt_book_summary` and query Q2 add up all the
  editions of a work, so a book is counted and ranked once (34,911 books, 93,387 editions).
- **No NULL in keys or text attributes.** Failed lookups point to the Unknown member (key -1). Text
  attributes (ISBNs, language, genres, nationality, country) hold `'Unknown'` instead of NULL, enforced by
  NOT NULL in the contracts. `edition_count` defaults to 1.
- **NULL kept only for unknown measurements.** `publication_yr`, `page_count` and `rating_score` (text
  reviews without stars) stay NULL when unknown: any number would be wrong and would bias averages, while
  AVG() ignores NULLs.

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

Two layers of protection:

- **Constraints (stop bad rows).** dbt model contracts create the mart tables with the star-schema DDL:
  types, primary keys, unique, not null and check constraints. Foreign keys are added after the bulk insert
  and validated in one pass.
- **Data tests (measure and report).** 81 dbt tests, each tagged with its type, run with
  `docker compose --profile pipeline run --rm quality`. Failing rows are stored in the schema `quality`
  (one table per test) and `warehouse/quality_report.py` writes the summary
  ([docs/data_quality_report.md](docs/data_quality_report.md)). A single type can be run with
  `dbt test -s tag:integrity` (or `domain`, `volume`, `currency`).

| Type | What is checked |
|---|---|
| integrity | Unique and not-null keys in staging, intermediate and mart; orphan checks (`relationships`) from the fact to every dimension; authors listed in books exist; share of facts pointing to the "Unknown" member (book and date 0 %, author at most 1 %, publisher at most 15 %); helpful votes only on review texts |
| domain | Ratings in 0-5 (source) and 1-5 (mart); lengths and votes not negative; patterns of ISBN-13, ISBN-10, language code, user ID and date key; publication year 1450-2018; page count at most 5,000; negative vote counts in the raw reviews |
| volume | `COUNT(*) > 0`; every raw table has the rows logged by the load (`raw._load_log`); the fact keeps every rating of `int_ratings`; every text review reaches the fact; minimum sizes of the fact and dimensions |
| currency | No rating after the end of the dataset (2017) or today; ratings before the Goodreads launch (2007); `dim_date` without gaps and within 1990-2017 |

Known anomalies are tests with `warn_if: '>0'` and `error_if` above a threshold: they warn when present and
fail only if the problem grows. Last run: **61 pass, 8 warn, 0 error, 41 s**.

| Warning | Rows | Decision |
|---|---:|---|
| ISBN-13 not `97[89]` + 10 digits | 727 | Kept as in Goodreads (10 or 12 digits, other prefixes) |
| ISBN-10 malformed | 122 | Kept |
| Publication year outside 1450-2018 | 98 | Kept; typos (2, 2994) and Persian-calendar years (1378-1394) |
| Page count above 5,000 | 3 | Kept |
| Language code `--` | 1 | Kept |
| Negative vote counts in raw reviews | 226 | Cleaning rule: set to 0 in staging |
| Ratings dated before 2007 | 145 | Kept; probably imported from other sites |
| Votes on rows without review text | 343 | Kept; reviews whose text is empty in the source |

The 1,246 reviews of the source file that do not appear as text reviews in the fact have an empty text:
they are not text reviews, and they reach the fact only when they carry a star rating.

Cleaning rules in staging: empty strings become NULL; malformed numbers and dates become NULL instead of
failing the build; negative vote counts become 0.

## Advanced analytics (Part 4)

`analytics/queries/` holds one SQL file per business question of Milestone 1, using window functions
(`RANK`, `DENSE_RANK`, `LAG`, moving `AVG`, `NTILE`), CTEs and OLAP aggregations (`ROLLUP`, `CUBE`,
`GROUPING SETS`). `analytics/benchmark.py` runs every query (one warm-up run, then 3 timed runs), saves each
result to `analytics/results/<query>.csv`, each `EXPLAIN (ANALYZE, BUFFERS)` plan to
`analytics/results/plans/`, and the summary to [analytics/results/benchmark.md](analytics/results/benchmark.md).

```
docker compose -f src/docker-compose.yml --profile pipeline run --rm analytics
docker compose -f src/docker-compose.yml --profile pipeline run --rm analytics python -m analytics.benchmark --only q05 --runs 5
```

Measured run: nine of the eleven queries take under 3.5 s. The user-bias query takes 10.5 s with a window
function over the 14.7 M ratings and 6.9 s rewritten with a per-book `GROUP BY` and a hash join (`q05b`).

## Dashboard and Reverse ETL (Part 5)

Both read the **reporting** layer: three small dbt tables built from the star schema
(`warehouse/models/reporting/`), so they answer in milliseconds instead of scanning the 14.8 M-row fact table.

| Table | Rows | Content |
|---|---:|---|
| `reporting.rpt_book_summary` | 93,387 | Per book: ratings, average, Bayesian weighted rating (m = 100), 5-star share, rank in its genre |
| `reporting.rpt_monthly_genre` | 1,287 | Ratings, reviews and rating sum per month and primary genre since 2007 |
| `reporting.rpt_kpis` | 1 | Headline figures and Wikidata coverage |

**Dashboard** (Streamlit, own image `dashboard/Dockerfile`):

```
docker compose -f src/docker-compose.yml --profile dashboard up -d --build dashboard
```

Open http://localhost:8501. Filters: genre, years, minimum ratings per book. Tabs: monthly trend with
12-month moving average, best books by weighted rating and most-rated books, average rating by genre and by
author nationality (with Wikidata coverage), and failing rows of each data quality test (schema `quality`).

**Reverse ETL** (`reverse_etl/`): writes the per-book insights into `book_insights` of a separate operational
database (`app_db`, container `bookshop_app_db`, port 5433, database `bookshop`), as a catalogue application
would read them. The 50 best books of each genre by weighted rating are flagged `is_recommended`.

```
docker compose -f src/docker-compose.yml up -d app_db
docker compose -f src/docker-compose.yml --profile pipeline run --rm reverse_etl
```

The sync copies the source into a temporary table and runs one `INSERT ... ON CONFLICT DO UPDATE` that only
touches rows whose values changed, then deletes books no longer in the source, all in one transaction. Every
run is logged in `sync_runs`. Measured: first run 92,782 inserted; second run 92,782 unchanged; after
altering 3 rows and adding one unknown book by hand, 3 updated and 1 deleted (1.1 s).
