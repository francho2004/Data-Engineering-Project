-- Q5 (b). Same answer as Q5, rewritten for speed: the book average is computed once per book
-- (GROUP BY, about 93,000 rows) and joined back with a hash join, instead of a window function
-- that needs the 14.7 million ratings sorted by book.
with book_avg as (
    select book_key, avg(rating_score) as avg_rating
    from mart.fact_book_ratings
    where rating_score is not null
    group by book_key
),
users as (
    select f.user_id, count(*) as n_ratings, avg(f.rating_score - b.avg_rating) as bias
    from mart.fact_book_ratings as f
    join book_avg as b using (book_key)
    where f.rating_score is not null
    group by f.user_id
    having count(*) >= 10
)
select count(*)                                                   as users,
       count(*) filter (where bias < 0)                           as negative_bias,
       round(100.0 * count(*) filter (where bias < 0) / count(*), 1)    as negative_pct,
       count(*) filter (where bias <= -0.5)                       as strong_negative_bias,
       count(*) filter (where bias >= 0.5)                        as strong_positive_bias,
       round(avg(bias)::numeric, 3)                               as mean_bias,
       round((percentile_cont(0.5) within group (order by bias))::numeric, 3) as median_bias
from users;
