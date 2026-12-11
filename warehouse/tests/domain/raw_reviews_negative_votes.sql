-- Domain (source anomaly behind a cleaning rule): vote counts cannot be negative, but some raw
-- reviews have them. stg_goodreads__reviews sets them to 0. Known anomaly: 226 reviews.
{{ config(severity='error', warn_if='>0', error_if='>1000') }}
select review_id, n_votes
from {{ source('raw', 'goodreads_reviews') }}
where btrim(n_votes) ~ '^-[0-9]+$'
