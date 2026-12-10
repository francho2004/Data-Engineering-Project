-- One row per text review of a book in the extracted subset. The text itself is reduced to its length.
select
    review_id,
    user_id,
    {{ to_bigint('book_id') }}                 as book_id,
    {{ to_int('rating', 'smallint', 1) }}      as rating,
    length(coalesce(review_text, ''))          as review_length,
    -- 226 reviews have negative vote counts (down to -3) in the source: treated as 0.
    greatest(coalesce({{ to_int('n_votes') }}, 0), 0) as n_votes,
    coalesce({{ to_int('n_comments') }}, 0)    as n_comments,
    {{ goodreads_date('date_added') }}         as date_added
from {{ source('raw', 'goodreads_reviews') }}
