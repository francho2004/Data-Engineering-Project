-- One row per calendar day between the first and the last rating, plus the -1 "unknown date" member.
with days as (
    select d::date as full_date
    from generate_series(
        (select min(date_added) from {{ ref('int_ratings') }}),
        (select max(date_added) from {{ ref('int_ratings') }}),
        interval '1 day'
    ) as d
)
select
    to_char(full_date, 'YYYYMMDD')::integer          as date_key,
    full_date,
    extract(year from full_date)::smallint           as year,
    extract(quarter from full_date)::smallint        as quarter,
    extract(month from full_date)::smallint          as month,
    trim(to_char(full_date, 'Day'))                  as day_of_week
from days
union all
select -1, null, null, null, null, 'Unknown'
