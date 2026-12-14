-- One row of headline figures for the dashboard, including the Wikidata coverage of the ratings.
select count(*)                                                        as n_rows,
       count(f.rating_score)                                           as n_ratings,
       count(*) filter (where f.review_length > 0)                     as n_text_reviews,
       count(distinct f.user_id)                                       as n_users,
       count(distinct f.book_key)                                      as n_editions,
       count(distinct b.work_id)                                       as n_books,
       round(avg(f.rating_score), 3)                                   as avg_rating,
       round(100.0 * count(*) filter (where a.nationality <> 'Unknown') / count(*), 1) as pct_with_nationality,
       round(100.0 * count(*) filter (where p.country <> 'Unknown') / count(*), 1)     as pct_with_country,
       (select min(full_date) from {{ ref('dim_date') }})              as first_date,
       (select max(full_date) from {{ ref('dim_date') }})              as last_date
from {{ ref('fact_book_ratings') }} as f
join {{ ref('dim_book') }} as b using (book_key)
join {{ ref('dim_author') }} as a using (author_id)
join {{ ref('dim_publisher') }} as p using (publisher_key)
