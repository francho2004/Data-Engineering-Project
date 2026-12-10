-- Wikidata publishers matched by label or alias. One Goodreads name can match several items.
select
    publisher_name,
    publisher_qid,
    {{ empty_to_null('countries') }}          as countries,
    {{ empty_to_null('parent_countries') }}   as parent_countries
from {{ source('raw', 'wikidata_publishers') }}
