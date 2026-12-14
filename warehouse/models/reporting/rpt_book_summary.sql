-- One row per book with ratings: the per-book insight used by the dashboard and written back to the
-- operational database by the Reverse ETL (python -m reverse_etl).
-- weighted_rating is a Bayesian average: it pulls books with few ratings towards the global mean,
--   weighted = n / (n + m) * avg + m / (n + m) * global_mean,  m = var('bayes_min_ratings')
-- so a book with 3 five-star ratings does not outrank one with 50,000 ratings averaging 4.6.
{% set m = var('bayes_min_ratings', 100) %}
with stats as (
    select f.book_key,
           max(f.author_id)                                   as author_id,
           max(f.publisher_key)                               as publisher_key,
           count(f.rating_score)                              as n_ratings,
           avg(f.rating_score)                                as avg_rating,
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
select b.book_id,
       b.title,
       coalesce(nullif(b.primary_genre, ''), 'Unknown')      as primary_genre,
       b.publication_yr,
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
           rank() over (partition by coalesce(nullif(b.primary_genre, ''), 'Unknown'), s.n_ratings >= {{ m }}
                        order by s.weighted_rating desc)
       end                                                    as rank_in_genre
from scored as s
join {{ ref('dim_book') }} as b using (book_key)
join {{ ref('dim_author') }} as a using (author_id)
join {{ ref('dim_publisher') }} as p using (publisher_key)
