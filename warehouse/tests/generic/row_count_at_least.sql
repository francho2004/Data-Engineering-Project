{#- Volume: the model has at least min_rows rows (COUNT(*) > 0 by default). -#}
{% test row_count_at_least(model, min_rows=1) %}
select n
from (select count(*) as n from {{ model }}) as c
where n < {{ min_rows }}
{% endtest %}
