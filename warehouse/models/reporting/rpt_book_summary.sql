-- One row per rated book (Goodreads work): the per-book insight used by the dashboard and written back to
-- the operational database by the Reverse ETL (python -m reverse_etl).
-- Goodreads gives each edition its own book_id, so ratings are added up over all the editions of a work
-- (Twilight: 45 editions, 234,610 ratings). The book is shown with its most rated edition (book_id, title,
-- author, publisher), which is also the key written to the operational database.
-- weighted_rating is a Bayesian average: it pulls books with few ratings towards the global mean,
--   weighted = n / (n + m) * avg + m / (n + m) * global_mean,  m = var('bayes_min_ratings')
-- so a book with 3 five-star ratings does not outrank one with 50,000 ratings averaging 4.6.
{% set m = var('bayes_min_ratings', 100) %}
with by_edition as (
    select f.book_key,
           max(f.author_id)                                   as author_id,
           max(f.publisher_key)                               as publisher_key,
           count(f.rating_score)                              as n_ratings,
           sum(f.rating_score)                                as sum_rating,
           count(*)                                           as n_rows,
           count(*) filter (where f.review_length > 0)        as n_text_reviews,
           count(*) filter (where f.rating_score = 5)         as n_five_star,
           sum(f.votes_helpful)                               as votes_helpful,
           min(d.full_date)                                   as first_rating_date,
           max(d.full_date)                                   as last_rating_date
    from {{ ref('fact_book_ratings') }} as f
    left join {{ ref('dim_date') }} as d using (date_key)
    where f.book_key <> -1
    group by f.book_key
),
editions as (
    -- the most rated edition represents the work (ties: lowest book_id)
    select e.*, b.work_id, b.book_id,
           row_number() over (partition by b.work_id order by e.n_ratings desc, e.n_rows desc, b.book_id) as edition_rank
    from by_edition as e
    join {{ ref('dim_book') }} as b using (book_key)
),
stats as (
    select work_id,
           count(*)                                           as n_editions,
           sum(n_ratings)                                     as n_ratings,
           sum(sum_rating)::numeric / nullif(sum(n_ratings), 0) as avg_rating,
           sum(n_text_reviews)                                as n_text_reviews,
           sum(n_five_star)                                   as n_five_star,
           sum(votes_helpful)                                 as votes_helpful,
           min(first_rating_date)                             as first_rating_date,
           max(last_rating_date)                              as last_rating_date
    from editions
    group by work_id
),
global_mean as (
    select sum(avg_rating * n_ratings) / sum(n_ratings) as c
    from stats
    where n_ratings > 0
),
scored as (
    select s.*,
           case when s.n_ratings > 0 then
               s.n_ratings::numeric / (s.n_ratings + {{ m }}) * s.avg_rating
               + {{ m }}::numeric / (s.n_ratings + {{ m }}) * g.c
           end                                                as weighted_rating
    from stats as s
    cross join global_mean as g
)
select s.work_id,
       r.book_id,
       b.title,
       b.primary_genre,
       b.publication_yr,
       s.n_editions,
       a.author_id,
       a.author_name,
       a.nationality                                          as author_nationality,
       p.publisher_name,
       p.country                                              as publisher_country,
       s.n_ratings,
       round(s.avg_rating, 3)                                 as avg_rating,
       round(s.weighted_rating, 3)                            as weighted_rating,
       s.n_text_reviews,
       round(100.0 * s.n_five_star / nullif(s.n_ratings, 0), 1) as pct_five_star,
       s.votes_helpful,
       s.first_rating_date,
       s.last_rating_date,
       -- rank inside the genre, only among books with enough ratings to be compared
       case when s.n_ratings >= {{ m }} then
           rank() over (partition by b.primary_genre, s.n_ratings >= {{ m }}
                        order by s.weighted_rating desc)
       end                                                    as rank_in_genre
from scored as s
join editions as r on r.work_id = s.work_id and r.edition_rank = 1
join {{ ref('dim_book') }} as b on b.book_key = r.book_key
join {{ ref('dim_author') }} as a on a.author_id = r.author_id
join {{ ref('dim_publisher') }} as p on p.publisher_key = r.publisher_key
