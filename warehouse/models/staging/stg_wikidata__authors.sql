-- Wikidata people matched by Goodreads author ID (P2963). Several items can share one ID.
select
    {{ to_bigint('gr_author_id') }}    as author_id,
    author_qid,
    {{ empty_to_null('countries') }}   as countries
from {{ source('raw', 'wikidata_authors') }}
