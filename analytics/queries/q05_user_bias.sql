-- Q5. How many users have a negative bias, rating below each book's average?
-- Technique: CTEs + AVG() OVER (PARTITION BY book). Only users with at least 10 star ratings.
with rated as (
    select f.user_id,
           f.rating_score - avg(f.rating_score) over (partition by f.book_key) as deviation
    from mart.fact_book_ratings as f
    where f.rating_score is not null
),
users as (
    select user_id, count(*) as n_ratings, avg(deviation) as bias
    from rated
    group by user_id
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
