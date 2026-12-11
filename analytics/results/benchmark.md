# Benchmark of the analytical queries

Wall-clock time of 3 runs after one warm-up run, on PostgreSQL 16 (Docker).

| Query | Rows | Median (s) | Min (s) | Max (s) | Main plan operations |
|---|---:|---:|---:|---:|---|
| q01_top_authors | 20 | 0.44 | 0.40 | 0.45 | Sort, WindowAgg, Nested Loop, Gather Merge, Parallel Seq Scan, Index Scan |
| q02_most_rated_books | 20 | 0.58 | 0.58 | 0.59 | Sort, WindowAgg, Hash Join, Seq Scan, Gather Merge, Parallel Seq Scan |
| q03_genre_rollup | 42 | 2.56 | 2.47 | 2.74 | Sort, MixedAggregate, Hash Join, Seq Scan |
| q04a_ratings_by_period | 186 | 2.63 | 2.53 | 2.74 | Sort, HashAggregate, Hash Join, Seq Scan |
| q04b_monthly_trend | 131 | 1.09 | 1.04 | 1.11 | WindowAgg, Gather Merge, Sort, Hash Join, Parallel Seq Scan, Seq Scan |
| q05_user_bias | 1 | 10.54 | 10.47 | 10.97 | HashAggregate, WindowAgg, Index Scan |
| q05b_user_bias_hash | 1 | 6.88 | 6.78 | 6.99 | Gather Merge, Sort, Hash Join, Parallel Seq Scan, HashAggregate, Seq Scan |
| q06_reviewers_vs_stars | 2 | 0.62 | 0.60 | 0.65 | Gather Merge, Sort, Parallel Seq Scan |
| q07_nationality_country_cube | 55 | 3.18 | 3.02 | 3.28 | Sort, MixedAggregate, Hash Join, Seq Scan |
| q08_review_length_votes | 10 | 1.14 | 1.10 | 1.16 | Sort, WindowAgg, Gather Merge, Parallel Seq Scan, HashAggregate, Nested Loop |
| q09_length_editions | 20 | 1.87 | 1.64 | 1.91 | Sort, HashAggregate, Hash Join, Seq Scan |
