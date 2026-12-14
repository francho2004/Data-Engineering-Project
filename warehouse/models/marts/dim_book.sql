-- One row per book edition in the catalogue. Goodreads gives every edition its own book_id, so the same
-- book appears many times (Twilight has 45 rated editions). work_id groups the editions of one book:
-- reports and rankings group by work_id so a book is counted once.
-- publication_yr is the edition's year, or the work's original year when the edition has none.
-- edition_count is the number of editions of the work.
-- No NULL in text attributes: a missing value is 'Unknown', so filters and GROUP BY show it explicitly.
-- publication_yr and page_count stay NULL when unknown: any number would be a wrong value and would
-- bias averages.
select
    row_number() over (order by b.book_id)                    as book_key,
    b.book_id,
    b.work_id,
    coalesce(b.isbn13, 'Unknown')                             as isbn13,
    coalesce(b.isbn10, 'Unknown')                             as isbn10,
    b.title,
    coalesce(b.publication_year, w.original_publication_year) as publication_yr,
    b.page_count,
    coalesce(w.books_count, 1)                                as edition_count,
    coalesce(b.language_code, 'Unknown')                      as language_code,
    coalesce(nullif(g.primary_genre, ''), 'Unknown')          as primary_genre,
    coalesce(nullif(g.sub_genre, ''), 'Unknown')              as sub_genre
from {{ ref('stg_goodreads__books') }} as b
left join {{ ref('stg_goodreads__works') }} as w on w.work_id = b.work_id
left join {{ ref('int_book_genres') }} as g on g.book_id = b.book_id
union all
select -1, -1, -1, 'Unknown', 'Unknown', 'Unknown', null, null, 1, 'Unknown', 'Unknown', 'Unknown'
