-- Fact table: one row per rating or text review a user gave to a book.
-- Primary key: (date_key, book_key, user_id). user_id is a degenerate dimension (Goodreads only
-- publishes an anonymised ID, so a user dimension would hold no attributes).
-- Dimension lookups that find nothing point to the -1 "Unknown" member, so no row is lost.
select
    coalesce(to_char(r.date_added, 'YYYYMMDD')::integer, -1)          as date_key,
    coalesce(b.book_key, -1)                                          as book_key,
    r.user_id,
    coalesce(ma.author_id, -1)                                        as author_id,
    coalesce(p.publisher_key, -1)                                     as publisher_key,
    r.rating_score,
    r.review_length,
    r.votes_helpful
from {{ ref('int_ratings') }} as r
left join {{ ref('dim_book') }} as b
    on b.book_id = r.book_id
left join {{ ref('stg_goodreads__books') }} as sb
    on sb.book_id = r.book_id
left join {{ ref('int_book_primary_author') }} as pa
    on pa.book_id = r.book_id
left join {{ ref('dim_author') }} as ma
    on ma.author_id = pa.author_id
left join {{ ref('dim_publisher') }} as p
    on p.publisher_name = sb.publisher_name
