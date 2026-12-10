-- All Goodreads authors (whole catalogue).
select
    {{ to_bigint('author_id') }}   as author_id,
    {{ empty_to_null('name') }}    as author_name
from {{ source('raw', 'goodreads_authors') }}
