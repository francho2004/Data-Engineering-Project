-- Q4 (a). How does the number of ratings evolve per year, quarter and month?
-- Technique: GROUPING SETS over the date hierarchy of dim_date, in one pass over the fact.
select d.year,
       d.quarter,
       d.month,
       case when grouping(d.quarter) = 0 then 'quarter'
            when grouping(d.month) = 0   then 'month'
            else 'year' end                     as level,
       count(*)                                 as n_ratings,
       round(avg(f.rating_score), 3)            as avg_rating
from mart.fact_book_ratings as f
join mart.dim_date as d using (date_key)
where d.year >= 2007
group by grouping sets ((d.year), (d.year, d.quarter), (d.year, d.month))
order by d.year, level desc, d.quarter, d.month;
