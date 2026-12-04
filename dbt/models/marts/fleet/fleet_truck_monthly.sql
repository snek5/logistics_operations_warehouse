-- Grain: truck x month, for every month a truck ran a trip or had maintenance.
-- utilization_rate = trips / days in month (same definition as the source system).
with trips as (
    select
        truck_id,
        dispatch_month                              as month_start_date,
        count(*)                                    as trips_completed,
        sum(actual_distance_miles)                  as total_miles,
        sum(actual_duration_hours)                  as driving_hours,
        sum(idle_time_hours)                        as idle_hours,
        sum(fuel_gallons_used)                      as fuel_gallons_used,
        round(avg(average_mpg), 2)                  as average_mpg,
        sum(linehaul_revenue)                       as linehaul_revenue,
        sum(total_revenue)                          as total_revenue,
        sum(estimated_fuel_cost)                    as estimated_fuel_cost
    from {{ ref('fct_trips') }}
    where truck_id <> '{{ var("unknown_key") }}'
    group by 1, 2
),
maintenance as (
    select
        truck_id,
        date_trunc('month', maintenance_date)::date as month_start_date,
        count(*)                                    as maintenance_events,
        sum(total_cost)                             as maintenance_cost,
        sum(downtime_hours)                         as downtime_hours
    from {{ ref('fct_maintenance_events') }}
    group by 1, 2
),
truck_months as (
    select truck_id, month_start_date from trips
    union
    select truck_id, month_start_date from maintenance
)

select
    tm.truck_id,
    tk.make,
    tk.model_year,
    tk.home_terminal,
    tm.month_start_date,
    coalesce(t.trips_completed, 0)                  as trips_completed,
    coalesce(t.total_miles, 0)                      as total_miles,
    coalesce(t.driving_hours, 0)                    as driving_hours,
    coalesce(t.idle_hours, 0)                       as idle_hours,
    coalesce(t.fuel_gallons_used, 0)                as fuel_gallons_used,
    t.average_mpg,
    coalesce(t.linehaul_revenue, 0)                 as linehaul_revenue,
    coalesce(t.total_revenue, 0)                    as total_revenue,
    coalesce(t.estimated_fuel_cost, 0)              as estimated_fuel_cost,
    coalesce(m.maintenance_events, 0)               as maintenance_events,
    coalesce(m.maintenance_cost, 0)                 as maintenance_cost,
    coalesce(m.downtime_hours, 0)                   as downtime_hours,
    round(coalesce(t.trips_completed, 0)::numeric / d.days_in_month, 3) as utilization_rate,
    round(coalesce(m.maintenance_cost, 0) / nullif(t.total_miles, 0), 4) as maintenance_cost_per_mile,
    round(t.total_revenue / nullif(t.total_miles, 0), 4) as revenue_per_mile
from truck_months as tm
inner join {{ ref('dim_truck') }} as tk on tk.truck_id = tm.truck_id
inner join {{ ref('dim_date') }} as d on d.date_day = tm.month_start_date
left join trips as t
    on t.truck_id = tm.truck_id and t.month_start_date = tm.month_start_date
left join maintenance as m
    on m.truck_id = tm.truck_id and m.month_start_date = tm.month_start_date
