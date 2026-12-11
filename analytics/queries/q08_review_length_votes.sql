-- Q8. Do longer reviews receive more helpful votes?
-- Technique: NTILE(10) deciles of review length + Pearson correlation over all text reviews.
with reviews as (
    select f.review_length,
           f.votes_helpful,
           ntile(10) over (order by f.review_length) as length_decile
    from mart.fact_book_ratings as f
    where f.review_length > 0
),
overall as (
    select round(corr(review_length, votes_helpful)::numeric, 3) as corr_length_votes
    from reviews
)
select r.length_decile,
       min(r.review_length)                                             as min_length,
       max(r.review_length)                                             as max_length,
       count(*)                                                         as n_reviews,
       round(avg(r.votes_helpful), 2)                                   as avg_votes,
       round(100.0 * count(*) filter (where r.votes_helpful > 0) / count(*), 1) as pct_with_votes,
       o.corr_length_votes
from reviews as r
cross join overall as o
group by r.length_decile, o.corr_length_votes
order by r.length_decile;
