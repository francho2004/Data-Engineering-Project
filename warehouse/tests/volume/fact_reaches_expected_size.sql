-- Volume: the fact table and the dimensions reach the minimum sizes expected for the extracted subset.
-- Thresholds are about 90 % of the measured run, so a partial download or load is detected.
with expected(table_name, min_rows) as (
    values ('fact_book_ratings', 13000000), ('dim_book', 85000), ('dim_author', 20000),
           ('dim_publisher', 9000), ('dim_date', 9000)
),
measured as (
    select 'fact_book_ratings' as table_name, count(*) as n from {{ ref('fact_book_ratings') }}
    union all select 'dim_book', count(*) from {{ ref('dim_book') }}
    union all select 'dim_author', count(*) from {{ ref('dim_author') }}
    union all select 'dim_publisher', count(*) from {{ ref('dim_publisher') }}
    union all select 'dim_date', count(*) from {{ ref('dim_date') }}
)
select e.table_name, e.min_rows, m.n
from expected as e
join measured as m using (table_name)
where m.n < e.min_rows
