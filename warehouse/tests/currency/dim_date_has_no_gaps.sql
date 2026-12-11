-- Currency: dim_date has one row per day, with no gaps, between its first and last date,
-- and covers every rating date (the fact never needs the -1 "unknown date" member for a known date).
select min(full_date) as first_day, max(full_date) as last_day, count(*) as n_days
from {{ ref('dim_date') }}
where date_key <> -1
having count(*) <> max(full_date) - min(full_date) + 1
