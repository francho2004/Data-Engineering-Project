-- Q9. Are long books, or books with many editions, rated higher?
-- Technique: CTE + WIDTH_BUCKET() on page count and edition count, both in one GROUPING SETS pass.
-- Page buckets of 100 pages up to 1,000 (bucket 11 = more); edition buckets on a log scale.
with rated as (
    select f.rating_score,
           width_bucket(b.page_count, 0, 1000, 10)                     as page_bucket,
           width_bucket(b.edition_count, array[1, 2, 5, 10, 25, 50, 100, 250]) as edition_bucket
    from mart.fact_book_ratings as f
    join mart.dim_book as b using (book_key)
    where f.rating_score is not null
)
select case when grouping(page_bucket) = 0 then 'page_count' else 'edition_count' end as dimension,
       case when grouping(page_bucket) = 0
            then case when page_bucket is null then 'Unknown'
                      when page_bucket > 10 then '1000+'
                      else ((page_bucket - 1) * 100)::text || '-' || (page_bucket * 100 - 1)::text end
            else case coalesce(edition_bucket, 0) when 0 then 'Unknown' when 1 then '1' when 2 then '2-4' when 3 then '5-9'
                      when 4 then '10-24' when 5 then '25-49' when 6 then '50-99' when 7 then '100-249'
                      else '250+' end
       end                                                            as bucket,
       count(*)                                                       as n_ratings,
       round(avg(rating_score), 3)                                    as avg_rating
from rated
group by grouping sets ((page_bucket), (edition_bucket))
order by dimension desc, coalesce(page_bucket, -1), coalesce(edition_bucket, -1);
