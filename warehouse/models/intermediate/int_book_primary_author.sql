-- Main author of each book: the first listed author without a role (translators, illustrators... have one).
-- If every author has a role, the first listed author is used.
with ranked as (
    select
        book_id,
        author_id,
        row_number() over (partition by book_id order by role is not null, author_position) as rn
    from {{ ref('stg_goodreads__book_authors') }}
)
select book_id, author_id
from ranked
where rn = 1
