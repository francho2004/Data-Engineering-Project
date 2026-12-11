-- Q3. What is the average rating by primary genre and sub-genre, with subtotals per genre?
-- Technique: ROLLUP. GROUPING() tells subtotal and grand-total rows from rows with a NULL genre.
select case when grouping(b.primary_genre) = 1 then '(all genres)'
            else coalesce(nullif(b.primary_genre, ''), 'Unknown') end              as primary_genre,
       case when grouping(b.primary_genre) = 1 then '(total)'
            when grouping(b.sub_genre) = 1 then '(subtotal)'
            else coalesce(nullif(b.sub_genre, ''), 'Unknown') end                  as sub_genre,
       count(f.rating_score)                                                        as n_ratings,
       round(avg(f.rating_score), 3)                                                as avg_rating
from mart.fact_book_ratings as f
join mart.dim_book as b using (book_key)
where f.rating_score is not null
group by rollup (b.primary_genre, b.sub_genre)
having count(f.rating_score) >= 1000
order by grouping(b.primary_genre), primary_genre, grouping(b.sub_genre), n_ratings desc;
