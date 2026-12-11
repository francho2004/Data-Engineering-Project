-- Q4 (b). Monthly number of ratings with its 12-month moving average and year-on-year growth.
-- Technique: CTE + moving window (AVG() OVER ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) + LAG().
with monthly as (
    select date_trunc('month', d.full_date)::date as month,
           count(*)                               as n_ratings
    from mart.fact_book_ratings as f
    join mart.dim_date as d using (date_key)
    where d.year >= 2007
    group by 1
)
select month,
       n_ratings,
       round(avg(n_ratings) over (order by month rows between 11 preceding and current row)) as moving_avg_12m,
       lag(n_ratings, 12) over (order by month)                                               as n_ratings_year_before,
       round(100.0 * (n_ratings - lag(n_ratings, 12) over (order by month))
             / nullif(lag(n_ratings, 12) over (order by month), 0), 1)                        as yoy_growth_pct
from monthly
order by month;
