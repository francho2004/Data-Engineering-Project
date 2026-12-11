-- Q6. Do readers who write a review rate differently from those who only give stars?
-- Technique: conditional aggregation; the share of each star value per group.
select case when f.review_length > 0 then 'with review text' else 'stars only' end as rating_type,
       count(*)                                                     as n_ratings,
       round(avg(f.rating_score), 3)                                as avg_rating,
       round(stddev(f.rating_score), 3)                             as stddev_rating,
       round(100.0 * count(*) filter (where f.rating_score = 1) / count(*), 1) as pct_1,
       round(100.0 * count(*) filter (where f.rating_score = 2) / count(*), 1) as pct_2,
       round(100.0 * count(*) filter (where f.rating_score = 3) / count(*), 1) as pct_3,
       round(100.0 * count(*) filter (where f.rating_score = 4) / count(*), 1) as pct_4,
       round(100.0 * count(*) filter (where f.rating_score = 5) / count(*), 1) as pct_5
from mart.fact_book_ratings as f
where f.rating_score is not null
group by 1
order by 1;
