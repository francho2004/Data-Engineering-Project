{#- Cleaning helpers for the text columns of the raw schema.
    A value that does not match the expected format becomes NULL instead of failing the build. -#}

{% macro empty_to_null(column) -%}
nullif(btrim({{ column }}), '')
{%- endmacro %}

{% macro to_int(column, type='integer', max_digits=9) -%}
case when btrim({{ column }}) ~ '^-?[0-9]{1,{{ max_digits }}}$' then btrim({{ column }})::{{ type }} end
{%- endmacro %}

{% macro to_bigint(column) -%}
{{ to_int(column, 'bigint', 18) }}
{%- endmacro %}

{#- Goodreads dates look like 'Wed Mar 29 00:12:52 -0700 2017'. The calendar date is taken in the
    user's own time zone (the offset is ignored), so a late-evening rating stays on its day. -#}
{% macro goodreads_date(column) -%}
case
    when {{ column }} ~ '^[A-Z][a-z]{2} [A-Z][a-z]{2} [0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} [+-][0-9]{4} [0-9]{4}$'
    then to_date(substr({{ column }}, 5, 6) || ' ' || right({{ column }}, 4), 'Mon DD YYYY')
end
{%- endmacro %}

{#- Same normalisation as extract/ids.py:normalize_name, used to query Wikidata by publisher name. -#}
{% macro normalize_name(column) -%}
nullif(btrim(regexp_replace({{ column }}, '[\t\n\f\r ]+', ' ', 'g'), ' '), '')
{%- endmacro %}

{#- First value, in alphabetical order, of a '|'-separated list (deterministic choice). -#}
{% macro first_of_list(column) -%}
(select min(v) from unnest(string_to_array({{ column }}, '|')) as v)
{%- endmacro %}

{#- Adds a validated foreign key after the bulk insert (one join instead of a check per row). -#}
{% macro add_foreign_key(column, to_relation, to_column) -%}
alter table {{ this }} add constraint {{ this.identifier }}_{{ column }}_fk
    foreign key ({{ column }}) references {{ to_relation }} ({{ to_column }}) not valid;
alter table {{ this }} validate constraint {{ this.identifier }}_{{ column }}_fk
{%- endmacro %}
