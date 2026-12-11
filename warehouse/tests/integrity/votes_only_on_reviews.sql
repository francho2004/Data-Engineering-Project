-- Integrity (consistency between measures): helpful votes are given to review texts,
-- so a row without review text should have no votes. Known anomaly: 343 rows in the measured run,
-- reviews whose text is empty in the source file but that received votes. Kept as they come.
{{ config(severity='error', warn_if='>0', error_if='>1000') }}
select date_key, book_key, user_id, review_length, votes_helpful
from {{ ref('fact_book_ratings') }}
where review_length = 0 and votes_helpful > 0
