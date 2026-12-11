-- Q1. Which authors have the best average rating, among those with at least 1,000 ratings?
-- Technique: CTE + RANK(). Ties share a rank and leave a gap.
with author_stats as (
    select f.author_id,
           count(f.rating_score)                as n_ratings,
           avg(f.rating_score)                  as avg_rating
    from mart.fact_book_ratings as f
    where f.rating_score is not null
      and f.author_id <> -1
    group by f.author_id
    having count(f.rating_score) >= 1000
)
select rank() over (order by s.avg_rating desc)  as rank,
       a.author_name,
       coalesce(a.nationality, 'Unknown')         as nationality,
       s.n_ratings,
       round(s.avg_rating, 3)                     as avg_rating
from author_stats as s
join mart.dim_author as a using (author_id)
order by rank, s.n_ratings desc
limit 20;
