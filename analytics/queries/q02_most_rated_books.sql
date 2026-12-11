-- Q2. Which books receive the most ratings, and what is their average score?
-- Technique: DENSE_RANK() on the number of ratings, plus the book's rank inside its primary genre.
with book_stats as (
    select f.book_key,
           count(f.rating_score)  as n_ratings,
           avg(f.rating_score)    as avg_rating,
           count(*) filter (where f.review_length > 0) as n_text_reviews
    from mart.fact_book_ratings as f
    where f.book_key <> -1
    group by f.book_key
),
ranked as (
    select dense_rank() over (order by s.n_ratings desc)                           as rank,
           dense_rank() over (partition by b.primary_genre order by s.n_ratings desc) as rank_in_genre,
           b.title, b.primary_genre, s.n_ratings, s.n_text_reviews,
           round(s.avg_rating, 3) as avg_rating
    from book_stats as s
    join mart.dim_book as b using (book_key)
)
select rank, title, primary_genre, rank_in_genre, n_ratings, n_text_reviews, avg_rating
from ranked
where rank <= 20
order by rank;
