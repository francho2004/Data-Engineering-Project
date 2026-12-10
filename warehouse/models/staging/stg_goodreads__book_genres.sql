-- One row per (book, genre) with the number of users who shelved the book under that genre.
select
    {{ to_bigint('g.book_id') }}       as book_id,
    e.key                              as genre,
    {{ to_int('e.value') }}            as votes
from {{ source('raw', 'goodreads_book_genres') }} as g
cross join lateral jsonb_each_text(g.genres) as e(key, value)
