{#- Integrity: share of fact rows that point to the "Unknown" member (key -1) of a dimension.
    Fails when it is above max_share (0.05 = 5 %). The row returned shows the measured share. -#}
{% test unknown_share_at_most(model, column_name, max_share, unknown_key=-1) %}
select unknown_rows, total_rows, round(unknown_rows::numeric / nullif(total_rows, 0), 4) as share
from (
    select count(*) filter (where {{ column_name }} = {{ unknown_key }}) as unknown_rows,
           count(*)                                                     as total_rows
    from {{ model }}
) as c
where unknown_rows::numeric / nullif(total_rows, 0) > {{ max_share }}
{% endtest %}
