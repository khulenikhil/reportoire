{% macro archive_date() %}
  {%- set default_date = modules.pytz.timezone('UTC').localize(modules.datetime.datetime.now() - modules.datetime.timedelta(days=1)) -%}
  {{- return(var('archive_date', default_date.strftime('%Y-%m-%d')) ~ "-" ~ var('hour', default_date.strftime('%-I')) ) -}}
{% endmacro %}
