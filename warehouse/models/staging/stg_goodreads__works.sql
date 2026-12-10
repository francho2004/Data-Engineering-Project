-- Works group all editions of the same book. books_count is the number of editions.
select
    {{ to_bigint('work_id') }}                                 as work_id,
    {{ to_int('books_count') }}                                as books_count,
    {{ to_int('original_publication_year', 'smallint', 4) }}   as original_publication_year
from {{ source('raw', 'goodreads_works') }}
