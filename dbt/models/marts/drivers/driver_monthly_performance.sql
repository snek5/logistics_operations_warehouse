-- Grain: driver x month (months with at least one trip). Rebuilds the source
-- driver_monthly_metrics from transactions and adds safety and profitability.
select
    t.driver_id,
    d.driver_name,
    d.home_terminal,
    t.dispatch_month                                as month_start_date,
    count(*)                                        as trips_completed,
    sum(t.actual_distance_miles)                    as total_miles,
    sum(t.actual_duration_hours)                    as driving_hours,
    sum(t.fuel_gallons_used)                        as total_fuel_gallons,
    round(avg(t.average_mpg), 2)                    as average_mpg,
    round(avg(t.idle_time_hours), 1)                as average_idle_hours,
    sum(t.linehaul_revenue)                         as linehaul_revenue,
    sum(t.total_revenue)                            as total_revenue,
    sum(t.contribution_after_fuel)                  as contribution_after_fuel,
    round(sum(t.linehaul_revenue) / nullif(sum(t.actual_distance_miles), 0), 4) as linehaul_revenue_per_mile,
    round(avg(t.delivery_is_on_time::int), 3)       as on_time_delivery_rate,
    sum(t.incident_count)                           as incidents,
    sum(t.preventable_incident_count)               as preventable_incidents
from {{ ref('fct_trips') }} as t
inner join {{ ref('dim_driver') }} as d using (driver_id)
where t.driver_id <> '{{ var("unknown_key") }}'
group by 1, 2, 3, 4
