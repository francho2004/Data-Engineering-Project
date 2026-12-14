-- Ratings per month and primary genre since the Goodreads launch (2007). sum_rating is kept so that
-- the dashboard can average several genres exactly (sum of sums / sum of counts).
select date_trunc('month', d.full_date)::date                 as month,
       coalesce(nullif(b.primary_genre, ''), 'Unknown')      as primary_genre,
       count(*)                                               as n_rows,
       count(f.rating_score)                                  as n_ratings,
       count(*) filter (where f.review_length > 0)            as n_text_reviews,
       sum(f.rating_score)                                    as sum_rating,
       round(avg(f.rating_score), 3)                          as avg_rating
from {{ ref('fact_book_ratings') }} as f
join {{ ref('dim_date') }} as d using (date_key)
join {{ ref('dim_book') }} as b using (book_key)
where d.full_date >= date '2007-01-01'
group by 1, 2
