-- One row per (book, author) with the author's position in the list and role (NULL = main author).
select
    b.book_id,
    {{ to_bigint("a.elem ->> 'author_id'") }}         as author_id,
    {{ empty_to_null("a.elem ->> 'role'") }}          as role,
    a.author_position::integer                        as author_position
from {{ ref('stg_goodreads__books') }} as b
cross join lateral jsonb_array_elements(b.authors) with ordinality as a(elem, author_position)
where {{ empty_to_null("a.elem ->> 'author_id'") }} is not null
