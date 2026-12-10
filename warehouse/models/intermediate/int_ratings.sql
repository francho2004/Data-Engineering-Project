-- Grain of the fact table: one row per user-book interaction that carries a rating (1-5)
-- or a non-empty text review. Shelvings with neither (rating = 0 and no review text) are left out.
select
    i.review_id,
    i.user_id,
    i.book_id,
    nullif(i.rating, 0)                                   as rating_score,
    coalesce(r.review_length, 0)                          as review_length,
    coalesce(r.n_votes, 0)                                as votes_helpful,
    i.date_added
from {{ ref('stg_goodreads__interactions') }} as i
left join {{ ref('stg_goodreads__reviews') }} as r
    on r.review_id = i.review_id
where i.rating > 0
   or coalesce(r.review_length, 0) > 0
