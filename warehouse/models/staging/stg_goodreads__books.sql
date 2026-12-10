-- One row per book (edition) of the extracted subset. Empty strings become NULL; numbers are cast.
select
    {{ to_bigint('book_id') }}                        as book_id,
    {{ to_bigint('work_id') }}                        as work_id,
    {{ empty_to_null('isbn') }}                       as isbn10,
    {{ empty_to_null('isbn13') }}                     as isbn13,
    {{ empty_to_null('title') }}                      as title,
    {{ to_int('num_pages') }}                         as page_count,
    {{ to_int('publication_year', 'smallint', 4) }}   as publication_year,
    lower({{ empty_to_null('language_code') }})       as language_code,
    {{ normalize_name('publisher') }}                 as publisher_name,
    authors
from {{ source('raw', 'goodreads_books') }}
