-- Fails if the fact table lost or duplicated rows compared with the ratings it is built from.
select f.n as fact_rows, r.n as source_rows
from (select count(*) as n from {{ ref('fact_book_ratings') }}) as f,
     (select count(*) as n from {{ ref('int_ratings') }}) as r
where f.n <> r.n or f.n = 0
