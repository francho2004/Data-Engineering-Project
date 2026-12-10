-- Entity resolution: Goodreads author -> Wikidata person (exact match on P2963).
-- When several items share a Goodreads ID, the one with a country and the lowest QID wins.
-- With several countries of citizenship, the first in alphabetical order is kept (deterministic).
with ranked as (
    select
        author_id,
        author_qid,
        countries,
        row_number() over (
            partition by author_id
            order by countries is null, length(author_qid), author_qid
        ) as rn
    from {{ ref('stg_wikidata__authors') }}
)
select
    author_id,
    author_qid,
    {{ first_of_list('countries') }} as nationality
from ranked
where rn = 1
