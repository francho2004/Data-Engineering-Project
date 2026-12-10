-- One row per book in the catalogue. publication_yr is the edition's year, or the work's original year
-- when the edition has none. edition_count is the number of editions of the work.
-- book_id (Goodreads natural key) is kept so the fact can be looked up and traced back to the source.
select
    row_number() over (order by b.book_id)                    as book_key,
    b.book_id,
    b.isbn13,
    b.isbn10,
    b.title,
    coalesce(b.publication_year, w.original_publication_year) as publication_yr,
    b.page_count,
    w.books_count                                             as edition_count,
    b.language_code,
    g.primary_genre,
    g.sub_genre
from {{ ref('stg_goodreads__books') }} as b
left join {{ ref('stg_goodreads__works') }} as w on w.work_id = b.work_id
left join {{ ref('int_book_genres') }} as g on g.book_id = b.book_id
union all
select -1, null, null, null, 'Unknown', null, null, null, null, null, null
