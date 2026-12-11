{#- Domain: every non-NULL value of the column is between min_value and max_value (inclusive).
    `where` excludes rows such as the -1 "Unknown" members. -#}
{% test value_between(model, column_name, min_value=none, max_value=none, where=none) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} is not null
  {% if where %}and ({{ where }}){% endif %}
  and (
      false
      {% if min_value is not none %}or {{ column_name }} < {{ min_value }}{% endif %}
      {% if max_value is not none %}or {{ column_name }} > {{ max_value }}{% endif %}
  )
{% endtest %}
