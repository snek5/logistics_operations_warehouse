-- Grain: month. Network-wide KPIs for trend and seasonality analysis.
select
    dispatch_month                                  as month_start_date,
    count(*)                                        as loads,
    count(*) filter (where booking_type = 'Spot')   as spot_loads,
    count(*) filter (where booking_type = 'Contract') as contract_loads,
    count(*) filter (where booking_type = 'Dedicated') as dedicated_loads,
    count(*) filter (where load_type = 'Refrigerated') as refrigerated_loads,
    sum(actual_distance_miles)                      as total_miles,
    sum(linehaul_revenue)                           as linehaul_revenue,
    sum(fuel_surcharge)                             as fuel_surcharge,
    sum(accessorial_charges)                        as accessorial_charges,
    sum(total_revenue)                              as total_revenue,
    sum(estimated_fuel_cost)                        as estimated_fuel_cost,
    sum(contribution_after_fuel)                    as contribution_after_fuel,
    round(sum(contribution_after_fuel) / nullif(sum(total_revenue), 0), 4) as contribution_margin,
    round(sum(total_revenue) / nullif(sum(actual_distance_miles), 0), 4)   as revenue_per_mile,
    round(sum(actual_distance_miles) / nullif(sum(fuel_gallons_used), 0), 2) as fleet_mpg,
    max(fuel_price_per_gallon)                      as fuel_price_per_gallon,
    round(avg(delivery_is_on_time::int), 4)         as on_time_delivery_rate,
    sum(incident_count)                             as incidents
from {{ ref('fct_trips') }}
group by 1
