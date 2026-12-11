-- Q7. Do ratings differ by author nationality or by publisher country?
-- Technique: CUBE (every combination of the two attributes plus both totals).
-- Only groups with at least 10,000 ratings; NULL attributes are shown as 'Unknown'.
select case when grouping(a.nationality) = 1 then '(all)' else coalesce(a.nationality, 'Unknown') end as author_nationality,
       case when grouping(p.country) = 1 then '(all)' else coalesce(p.country, 'Unknown') end     as publisher_country,
       count(*)                          as n_ratings,
       round(avg(f.rating_score), 3)     as avg_rating
from mart.fact_book_ratings as f
join mart.dim_author as a using (author_id)
join mart.dim_publisher as p using (publisher_key)
where f.rating_score is not null
group by cube (a.nationality, p.country)
having count(*) >= 10000
order by grouping(a.nationality), grouping(p.country), n_ratings desc;
