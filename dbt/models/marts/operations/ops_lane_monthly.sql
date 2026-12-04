-- Grain: route x month. Lane profitability and service.
select
    t.route_id,
    r.lane,
    t.dispatch_month                                as month_start_date,
    count(*)                                        as loads,
    sum(t.actual_distance_miles)                    as total_miles,
    sum(t.linehaul_revenue)                         as linehaul_revenue,
    sum(t.total_revenue)                            as total_revenue,
    sum(t.estimated_fuel_cost)                      as estimated_fuel_cost,
    sum(t.contribution_after_fuel)                  as contribution_after_fuel,
    round(sum(t.contribution_after_fuel) / nullif(sum(t.total_revenue), 0), 4) as contribution_margin,
    round(sum(t.total_revenue) / nullif(sum(t.actual_distance_miles), 0), 4)   as revenue_per_mile,
    round(sum(t.linehaul_revenue) / nullif(sum(t.typical_distance_miles), 0), 4) as linehaul_rate_per_mile,
    max(r.base_rate_per_mile)                       as base_rate_per_mile,
    round(avg(t.actual_duration_hours), 2)          as avg_trip_hours,
    round(avg(t.delivery_is_on_time::int), 4)       as on_time_delivery_rate
from {{ ref('fct_trips') }} as t
inner join {{ ref('dim_route') }} as r using (route_id)
group by 1, 2, 3
