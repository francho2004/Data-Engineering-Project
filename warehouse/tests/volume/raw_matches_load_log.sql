-- Volume: every raw table is not empty and has exactly the rows that `python -m load` copied
-- from its source file (latest entry of raw._load_log). Returns the tables that do not match.
{%- set tables = ['goodreads_books', 'goodreads_authors', 'goodreads_works', 'goodreads_book_genres',
                  'goodreads_reviews', 'goodreads_interactions', 'wikidata_authors', 'wikidata_publishers'] %}
with counted as (
    {%- for t in tables %}
    select '{{ t }}' as table_name, count(*) as rows_in_table from {{ source('raw', t) }}
    {%- if not loop.last %} union all{% endif %}
    {%- endfor %}
),
logged as (
    select distinct on (table_name) table_name, rows_loaded, source_file
    from raw._load_log
    order by table_name, loaded_at desc
)
select c.table_name, c.rows_in_table, l.rows_loaded, l.source_file
from counted as c
left join logged as l using (table_name)
where c.rows_in_table = 0
   or l.rows_loaded is null
   or c.rows_in_table <> l.rows_loaded
