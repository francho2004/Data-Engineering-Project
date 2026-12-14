# Data quality report

Generated from the last `dbt test` run. 73 pass, 8 warn, 81 tests in total.

| Type | Model | Column | Test | Status | Failing rows | Seconds |
|---|---|---|---|---|---:|---:|
| integrity | (several) |  | book_authors_exist | pass | 0 | 4.1 |
| integrity | (several) |  | votes_only_on_reviews | warn | 343 | 0.3 |
| integrity | dim_author | author_id | not_null | pass | 0 | 0.0 |
| integrity | dim_author | author_id | unique | pass | 0 | 0.0 |
| integrity | dim_book | book_key | not_null | pass | 0 | 0.1 |
| integrity | dim_book | work_id | not_null | pass | 0 | 0.1 |
| integrity | dim_book | book_id | unique | pass | 0 | 0.0 |
| integrity | dim_book | book_key | unique | pass | 0 | 0.0 |
| integrity | dim_date | date_key | not_null | pass | 0 | 0.0 |
| integrity | dim_date | date_key | unique | pass | 0 | 0.1 |
| integrity | dim_date | full_date | unique | pass | 0 | 0.0 |
| integrity | dim_publisher | publisher_key | not_null | pass | 0 | 0.0 |
| integrity | dim_publisher | publisher_name | not_null | pass | 0 | 0.0 |
| integrity | dim_publisher | publisher_key | unique | pass | 0 | 0.0 |
| integrity | dim_publisher | publisher_name | unique | pass | 0 | 0.1 |
| integrity | fact_book_ratings | author_id | relationships | pass | 0 | 0.5 |
| integrity | fact_book_ratings | book_key | relationships | pass | 0 | 0.4 |
| integrity | fact_book_ratings | publisher_key | relationships | pass | 0 | 0.4 |
| integrity | fact_book_ratings | date_key | relationships | pass | 0 | 0.7 |
| integrity | fact_book_ratings | author_id | unknown_share_at_most | pass | 0 | 0.6 |
| integrity | fact_book_ratings | book_key | unknown_share_at_most | pass | 0 | 0.6 |
| integrity | fact_book_ratings | date_key | unknown_share_at_most | pass | 0 | 2.1 |
| integrity | fact_book_ratings | publisher_key | unknown_share_at_most | pass | 0 | 0.5 |
| integrity | int_author_nationality | author_id | not_null | pass | 0 | 0.0 |
| integrity | int_author_nationality | author_id | unique | pass | 0 | 0.0 |
| integrity | int_book_primary_author | book_id | not_null | pass | 0 | 0.0 |
| integrity | int_book_primary_author | book_id | unique | pass | 0 | 0.1 |
| integrity | int_publisher_country | publisher_name | not_null | pass | 0 | 0.0 |
| integrity | int_publisher_country | publisher_name | unique | pass | 0 | 0.0 |
| integrity | int_ratings | review_id | not_null | pass | 0 | 0.6 |
| integrity | int_ratings | review_id | unique | pass | 0 | 16.1 |
| integrity | rpt_book_summary | book_id | not_null | pass | 0 | 0.0 |
| integrity | rpt_book_summary | work_id | not_null | pass | 0 | 0.0 |
| integrity | rpt_book_summary | book_id | unique | pass | 0 | 0.1 |
| integrity | rpt_book_summary | work_id | unique | pass | 0 | 0.0 |
| integrity | rpt_monthly_genre | month | not_null | pass | 0 | 0.0 |
| integrity | stg_goodreads__authors | author_id | not_null | pass | 0 | 1.0 |
| integrity | stg_goodreads__authors | author_id | unique | pass | 0 | 1.9 |
| integrity | stg_goodreads__books | book_id | not_null | pass | 0 | 0.9 |
| integrity | stg_goodreads__books | book_id | unique | pass | 0 | 0.3 |
| integrity | stg_goodreads__interactions | review_id | not_null | pass | 0 | 1.3 |
| integrity | stg_goodreads__interactions | review_id | unique | pass | 0 | 28.5 |
| integrity | stg_goodreads__reviews | review_id | not_null | pass | 0 | 0.3 |
| integrity | stg_goodreads__reviews | review_id | unique | pass | 0 | 3.7 |
| domain | (several) |  | raw_reviews_negative_votes | warn | 226 | -0.8 |
| domain | dim_author | author_name | not_null | pass | 0 | 0.0 |
| domain | dim_book | isbn10 | matches_pattern | warn | 122 | 0.1 |
| domain | dim_book | isbn13 | matches_pattern | warn | 727 | 0.1 |
| domain | dim_book | language_code | matches_pattern | warn | 1 | 0.1 |
| domain | dim_book | title | not_null | pass | 0 | 0.1 |
| domain | dim_book | page_count | value_between | warn | 3 | 0.1 |
| domain | dim_book | publication_yr | value_between | warn | 98 | 0.0 |
| domain | dim_date | date_key | matches_pattern | pass | 0 | 0.0 |
| domain | fact_book_ratings | rating_score | accepted_values | pass | 0 | 0.7 |
| domain | fact_book_ratings | user_id | matches_pattern | pass | 0 | 7.9 |
| domain | fact_book_ratings | review_length | value_between | pass | 0 | 0.3 |
| domain | fact_book_ratings | votes_helpful | value_between | pass | 0 | 0.4 |
| domain | rpt_book_summary | avg_rating | value_between | pass | 0 | 0.1 |
| domain | rpt_book_summary | rank_in_genre | value_between | pass | 0 | 0.0 |
| domain | rpt_book_summary | weighted_rating | value_between | pass | 0 | 0.0 |
| domain | stg_goodreads__interactions | rating | accepted_values | pass | 0 | 5.3 |
| domain | stg_goodreads__reviews | rating | accepted_values | pass | 0 | 0.6 |
| volume | (several) |  | fact_keeps_every_rating | pass | 0 | 1.2 |
| volume | (several) |  | fact_reaches_expected_size | pass | 0 | 0.3 |
| volume | (several) |  | raw_matches_load_log | pass | 0 | 0.8 |
| volume | (several) |  | reviews_reach_fact | pass | 0 | 11.0 |
| volume | dim_author |  | row_count_at_least | pass | 0 | 0.0 |
| volume | dim_book |  | row_count_at_least | pass | 0 | 0.0 |
| volume | dim_date |  | row_count_at_least | pass | 0 | 0.0 |
| volume | dim_publisher |  | row_count_at_least | pass | 0 | 0.0 |
| volume | fact_book_ratings |  | row_count_at_least | pass | 0 | 0.4 |
| volume | rpt_book_summary |  | row_count_at_least | pass | 0 | 0.0 |
| volume | rpt_kpis |  | row_count_at_least | pass | 0 | 0.0 |
| volume | rpt_monthly_genre |  | row_count_at_least | pass | 0 | 0.0 |
| volume | stg_goodreads__books |  | row_count_at_least | pass | 0 | 0.0 |
| volume | stg_goodreads__interactions |  | row_count_at_least | pass | 0 | 1.1 |
| currency | (several) |  | dim_date_has_no_gaps | pass | 0 | 0.0 |
| currency | (several) |  | fact_dates_after_goodreads_launch | warn | 145 | 1.2 |
| currency | (several) |  | fact_dates_not_in_future | pass | 0 | 0.0 |
| currency | dim_date | year | value_between | pass | 0 | 0.0 |
| currency | stg_goodreads__interactions | date_added | not_null | pass | 0 | 26.6 |
