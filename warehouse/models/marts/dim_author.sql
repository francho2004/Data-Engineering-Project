-- Authors of the books in the catalogue, with nationality from Wikidata when the author is matched.
-- No NULL nationality: authors not matched in Wikidata get 'Unknown'.
-- Single key: the Goodreads author ID (author_id); -1 is the "Unknown" member.
with authors as (
    select distinct author_id from {{ ref('stg_goodreads__book_authors') }}
)
select
    k.author_id,
    a.author_name,
    coalesce(n.nationality, 'Unknown')   as nationality
from authors as k
left join {{ ref('stg_goodreads__authors') }} as a on a.author_id = k.author_id
left join {{ ref('int_author_nationality') }} as n on n.author_id = k.author_id
union all
select -1, 'Unknown', 'Unknown'
