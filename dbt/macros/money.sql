{#- Cast a currency amount (double precision in raw) to an exact decimal. -#}
{% macro money(column, precision=14) -%}
    round(({{ column }})::numeric, 2)::numeric({{ precision }}, 2)
{%- endmacro %}
