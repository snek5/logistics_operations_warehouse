-- One row per trip (= per load): execution + commercial + stops + safety + estimated fuel cost.
-- Fuel cost is ESTIMATED as gallons burned x that month's fleet average pump price, because
-- fuel-card purchases are not reconcilable to individual trips' consumption.
with trips as (
    select * from {{ ref('stg_trips') }}
),
loads as (
    select * from {{ ref('stg_loads') }}
),
routes as (
    select * from {{ ref('stg_routes') }}
),
stops as (
    select * from {{ ref('int_trip_stops') }}
),
incidents as (
    select * from {{ ref('int_trip_incidents') }}
),
fuel_price as (
    select * from {{ ref('int_fuel_price_monthly') }}
)

select
    trips.trip_id,
    trips.load_id,
    loads.customer_id,
    loads.route_id,
    trips.driver_id,
    trips.truck_id,
    trips.trailer_id,
    stops.pickup_facility_id,
    stops.delivery_facility_id,

    loads.load_date,
    trips.dispatch_date,
    date_trunc('month', trips.dispatch_date)::date  as dispatch_month,

    loads.load_type,
    loads.booking_type,
    trips.trip_status,
    loads.weight_lbs,
    loads.pieces,

    routes.typical_distance_miles,
    trips.actual_distance_miles,
    trips.actual_duration_hours,
    trips.idle_time_hours,
    trips.fuel_gallons_used,
    trips.average_mpg,

    loads.linehaul_revenue,
    loads.fuel_surcharge,
    loads.accessorial_charges,
    loads.total_revenue,
    fuel_price.avg_price_per_gallon                 as fuel_price_per_gallon,
    {{ money('trips.fuel_gallons_used * fuel_price.avg_price_per_gallon') }} as estimated_fuel_cost,

    stops.pickup_scheduled_at,
    stops.pickup_actual_at,
    stops.pickup_minutes_late,
    stops.pickup_detention_minutes,
    stops.pickup_is_on_time,
    stops.delivery_scheduled_at,
    stops.delivery_actual_at,
    stops.delivery_minutes_late,
    stops.delivery_detention_minutes,
    stops.delivery_is_on_time,

    coalesce(incidents.incident_count, 0)               as incident_count,
    coalesce(incidents.preventable_incident_count, 0)   as preventable_incident_count,
    coalesce(incidents.injury_incident_count, 0)        as injury_incident_count,
    coalesce(incidents.incident_claim_amount, 0)        as incident_claim_amount

from trips
inner join loads using (load_id)
inner join routes using (route_id)
left join stops using (trip_id)
left join incidents using (trip_id)
left join fuel_price
    on fuel_price.month_start_date = date_trunc('month', trips.dispatch_date)::date
