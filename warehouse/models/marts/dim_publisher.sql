-- No NULL country: publishers not matched in Wikidata get 'Unknown'.
-- Publishers as written in Goodreads (whitespace normalised), with country from Wikidata when matched.
with names as (
    select distinct publisher_name
    from {{ ref('stg_goodreads__books') }}
    where publisher_name is not null
)
select
    row_number() over (order by n.publisher_name)   as publisher_key,
    n.publisher_name,
    coalesce(p.country, 'Unknown')       as country
from names as n
left join {{ ref('int_publisher_country') }} as p on p.publisher_name = n.publisher_name
union all
select -1, 'Unknown', 'Unknown'
