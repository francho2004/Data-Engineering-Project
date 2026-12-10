-- Entity resolution: Goodreads publisher name -> Wikidata publisher (exact label or alias match).
-- Preference: item with its own country, then item whose parent organisation has one, then lowest QID.
with ranked as (
    select
        publisher_name,
        publisher_qid,
        coalesce(countries, parent_countries) as countries,
        row_number() over (
            partition by publisher_name
            order by countries is null, parent_countries is null, length(publisher_qid), publisher_qid
        ) as rn
    from {{ ref('stg_wikidata__publishers') }}
)
select
    publisher_name,
    publisher_qid,
    {{ first_of_list('countries') }} as country
from ranked
where rn = 1
