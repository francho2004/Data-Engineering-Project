-- One row per (user, book) shelving: read or not, rated (1-5) or not (0).
select
    review_id,
    user_id,
    {{ to_bigint('book_id') }}                 as book_id,
    lower(is_read) = 'true'                    as is_read,
    {{ to_int('rating', 'smallint', 1) }}      as rating,
    {{ goodreads_date('date_added') }}         as date_added
from {{ source('raw', 'goodreads_interactions') }}
