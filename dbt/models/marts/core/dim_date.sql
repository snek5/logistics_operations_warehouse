select
    d::date                                         as date_day,
    extract(year from d)::int                       as year,
    extract(quarter from d)::int                    as quarter,
    extract(month from d)::int                      as month,
    to_char(d, 'Mon')                               as month_name,
    to_char(d, 'YYYY-MM')                           as year_month,
    date_trunc('month', d)::date                    as month_start_date,
    date_trunc('quarter', d)::date                  as quarter_start_date,
    date_trunc('week', d)::date                     as week_start_date,
    extract(isodow from d)::int                     as day_of_week,
    to_char(d, 'Dy')                                as day_name,
    extract(isodow from d) in (6, 7)                as is_weekend,
    extract(day from date_trunc('month', d) + interval '1 month' - interval '1 day')::int as days_in_month
from generate_series(
    '{{ var("date_spine_start") }}'::date,
    '{{ var("date_spine_end") }}'::date,
    interval '1 day'
) as d
