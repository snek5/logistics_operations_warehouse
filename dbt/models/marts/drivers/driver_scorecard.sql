-- Grain: driver. Lifetime (2022-2024) performance and safety scorecard.
with perf as (
    select
        driver_id,
        count(*)                                    as trips_completed,
        min(dispatch_date)                          as first_trip_date,
        max(dispatch_date)                          as last_trip_date,
        sum(actual_distance_miles)                  as total_miles,
        sum(total_revenue)                          as total_revenue,
        sum(contribution_after_fuel)                as contribution_after_fuel,
        round(sum(actual_distance_miles) / nullif(sum(fuel_gallons_used), 0), 2) as fuel_efficiency_mpg,
        round(avg(idle_time_hours), 2)              as average_idle_hours,
        round(avg(delivery_is_on_time::int), 4)     as on_time_delivery_rate,
        round(avg(delivery_minutes_late), 1)        as avg_delivery_minutes_late
    from {{ ref('fct_trips') }}
    group by 1
),
safety as (
    select
        driver_id,
        count(*)                                    as incidents,
        count(*) filter (where is_preventable)      as preventable_incidents,
        count(*) filter (where is_at_fault)         as at_fault_incidents,
        count(*) filter (where is_injury)           as injury_incidents,
        sum(claim_amount)                           as claim_amount
    from {{ ref('fct_safety_incidents') }}
    group by 1
)

select
    d.driver_id,
    d.driver_name,
    d.employment_status,
    d.home_terminal,
    d.hire_date,
    d.tenure_years,
    d.years_experience,
    coalesce(p.trips_completed, 0)                  as trips_completed,
    p.first_trip_date,
    p.last_trip_date,
    coalesce(p.total_miles, 0)                      as total_miles,
    coalesce(p.total_revenue, 0)                    as total_revenue,
    coalesce(p.contribution_after_fuel, 0)          as contribution_after_fuel,
    round(p.total_revenue / nullif(p.total_miles, 0), 4) as revenue_per_mile,
    p.fuel_efficiency_mpg,
    p.average_idle_hours,
    p.on_time_delivery_rate,
    p.avg_delivery_minutes_late,
    coalesce(s.incidents, 0)                        as incidents,
    coalesce(s.preventable_incidents, 0)            as preventable_incidents,
    coalesce(s.at_fault_incidents, 0)               as at_fault_incidents,
    coalesce(s.injury_incidents, 0)                 as injury_incidents,
    coalesce(s.claim_amount, 0)                     as claim_amount,
    round(coalesce(s.incidents, 0) * 1000000.0 / nullif(p.total_miles, 0), 2) as incidents_per_million_miles
from {{ ref('dim_driver') }} as d
left join perf as p using (driver_id)
left join safety as s using (driver_id)
where d.driver_id <> '{{ var("unknown_key") }}'
