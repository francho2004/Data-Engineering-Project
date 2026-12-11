-- Currency: Goodreads was launched in January 2007, so earlier dates are suspicious
-- (imported from other sites or wrong). Known anomaly: 145 ratings in the measured run.
-- They are kept in the mart; the test warns, and fails only if there are many more.
{{ config(severity='error', warn_if='>0', error_if='>1000') }}
select f.date_key, d.full_date, f.book_key, f.user_id
from {{ ref('fact_book_ratings') }} as f
join {{ ref('dim_date') }} as d using (date_key)
where d.full_date < date '2007-01-01'
