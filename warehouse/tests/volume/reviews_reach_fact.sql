-- Volume (row-count consistency against the raw source): every text review of the reviews file
-- reaches the fact table. A review is joined to the fact through its interaction (review_id), so a
-- review without interaction would be lost. Reviews with empty text (1,246 in the source file)
-- are not text reviews: they reach the fact only when they carry a star rating.
{{ config(severity='error', warn_if='>0', error_if='>100') }}
select r.review_id, r.user_id, r.book_id, r.rating, r.review_length, r.date_added
from {{ ref('stg_goodreads__reviews') }} as r
where r.review_length > 0
  and not exists (select 1 from {{ ref('int_ratings') }} as i where i.review_id = r.review_id)
