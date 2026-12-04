-- Grain: month x incident type. Rates use total fleet miles in the month as exposure,
-- so they sum across incident types to the overall monthly rate.
with incidents as (
    select
        date_trunc('month', incident_date)::date    as month_start_date,
        incident_type,
        count(*)                                    as incidents,
        count(*) filter (where is_at_fault)         as at_fault_incidents,
        count(*) filter (where is_preventable)      as preventable_incidents,
        count(*) filter (where is_injury)           as injury_incidents,
        sum(vehicle_damage_cost)                    as vehicle_damage_cost,
        sum(cargo_damage_cost)                      as cargo_damage_cost,
        sum(claim_amount)                           as claim_amount
    from {{ ref('fct_safety_incidents') }}
    group by 1, 2
),
exposure as (
    select
        dispatch_month                              as month_start_date,
        sum(actual_distance_miles)                  as fleet_miles,
        count(*)                                    as fleet_trips
    from {{ ref('fct_trips') }}
    group by 1
)

select
    i.month_start_date,
    i.incident_type,
    i.incidents,
    i.at_fault_incidents,
    i.preventable_incidents,
    i.injury_incidents,
    i.vehicle_damage_cost,
    i.cargo_damage_cost,
    i.claim_amount,
    e.fleet_miles,
    e.fleet_trips,
    round(i.incidents * 1000000.0 / nullif(e.fleet_miles, 0), 3)             as incidents_per_million_miles,
    round(i.preventable_incidents * 1000000.0 / nullif(e.fleet_miles, 0), 3) as preventable_per_million_miles
from incidents as i
left join exposure as e using (month_start_date)
