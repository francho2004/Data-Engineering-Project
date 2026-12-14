-- Q2. Which books receive the most ratings, and what is their average score?
-- Technique: DENSE_RANK() on the number of ratings, plus the book's rank inside its primary genre.
-- A book is a Goodreads work: its editions (each with its own book_id) are added up, and the book is
-- named after its most rated edition.
with edition_stats as (
    select b.work_id, b.book_id, b.title, b.primary_genre,
           count(f.rating_score)  as n_ratings,
           sum(f.rating_score)    as sum_rating,
           count(*) filter (where f.review_length > 0) as n_text_reviews
    from mart.fact_book_ratings as f
    join mart.dim_book as b using (book_key)
    where f.book_key <> -1
    group by b.work_id, b.book_id, b.title, b.primary_genre
),
book_stats as (
    select work_id,
           (array_agg(title order by n_ratings desc, book_id))[1]          as title,
           (array_agg(primary_genre order by n_ratings desc, book_id))[1]  as primary_genre,
           count(*)                as n_editions,
           sum(n_ratings)          as n_ratings,
           sum(sum_rating)::numeric / nullif(sum(n_ratings), 0) as avg_rating,
           sum(n_text_reviews)     as n_text_reviews
    from edition_stats
    group by work_id
),
ranked as (
    select dense_rank() over (order by s.n_ratings desc)                           as rank,
           dense_rank() over (partition by s.primary_genre order by s.n_ratings desc) as rank_in_genre,
           s.title, s.primary_genre, s.n_editions, s.n_ratings, s.n_text_reviews,
           round(s.avg_rating, 3) as avg_rating
    from book_stats as s
)
select rank, title, primary_genre, rank_in_genre, n_editions, n_ratings, n_text_reviews, avg_rating
from ranked
where rank <= 20
order by rank;
