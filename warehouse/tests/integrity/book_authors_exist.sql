-- Integrity (orphan check at the source): every author listed in a book exists in the Goodreads
-- authors file. An orphan would end in the mart as an author without name.
{{ config(severity='error', warn_if='>0', error_if='>100') }}
select ba.book_id, ba.author_id
from {{ ref('stg_goodreads__book_authors') }} as ba
left join {{ ref('stg_goodreads__authors') }} as a on a.author_id = ba.author_id
where a.author_id is null
