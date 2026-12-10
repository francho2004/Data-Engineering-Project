-- Primary and secondary genre of each book: the two genres with the most votes (ties broken by name).
with ranked as (
    select
        book_id,
        genre,
        row_number() over (partition by book_id order by votes desc, genre) as rn
    from {{ ref('stg_goodreads__book_genres') }}
    where votes > 0
)
select
    book_id,
    max(genre) filter (where rn = 1) as primary_genre,
    max(genre) filter (where rn = 2) as sub_genre
from ranked
group by book_id
