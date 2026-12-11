{#- Domain: every non-NULL value of the column matches a PostgreSQL regular expression. -#}
{% test matches_pattern(model, column_name, regex) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} is not null
  and {{ column_name }}::text !~ '{{ regex }}'
{% endtest %}
