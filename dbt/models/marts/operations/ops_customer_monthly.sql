-- Grain: customer x month. Revenue, profitability and service level per account.
select
    t.customer_id,
    c.customer_name,
    c.customer_type,
    t.dispatch_month                                as month_start_date,
    count(*)                                        as loads,
    sum(t.weight_lbs)                               as total_weight_lbs,
    sum(t.actual_distance_miles)                    as total_miles,
    sum(t.total_revenue)                            as total_revenue,
    sum(t.contribution_after_fuel)                  as contribution_after_fuel,
    round(sum(t.contribution_after_fuel) / nullif(sum(t.total_revenue), 0), 4) as contribution_margin,
    round(avg(t.pickup_is_on_time::int), 4)         as on_time_pickup_rate,
    round(avg(t.delivery_is_on_time::int), 4)       as on_time_delivery_rate,
    round(avg(t.delivery_minutes_late), 1)          as avg_delivery_minutes_late,
    sum(t.total_detention_minutes)                  as total_detention_minutes,
    sum(t.accessorial_charges)                      as accessorial_charges,
    sum(t.incident_count)                           as incidents
from {{ ref('fct_trips') }} as t
inner join {{ ref('dim_customer') }} as c using (customer_id)
group by 1, 2, 3, 4
