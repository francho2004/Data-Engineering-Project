-- Currency: no rating is dated after the end of the dataset (UCSD Book Graph, crawled in 2017)
-- or after today. A later date would be a parsing error or corrupted data.
select f.date_key, d.full_date, count(*) as n_ratings
from {{ ref('fact_book_ratings') }} as f
join {{ ref('dim_date') }} as d using (date_key)
where d.full_date > least(date '2017-12-31', current_date)
group by f.date_key, d.full_date
