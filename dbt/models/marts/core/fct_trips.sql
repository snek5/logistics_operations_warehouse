-- Grain: one row per trip (trips and loads are 1:1). Central fact of the warehouse.
{%- set unk = "'" ~ var('unknown_key') ~ "'" %}
select
    trip_id,
    load_id,
    customer_id,
    route_id,
    coalesce(driver_id, {{ unk }})                  as driver_id,
    coalesce(truck_id, {{ unk }})                   as truck_id,
    coalesce(trailer_id, {{ unk }})                 as trailer_id,
    pickup_facility_id,
    delivery_facility_id,
    load_date,
    dispatch_date,
    dispatch_month,

    load_type,
    booking_type,
    trip_status,
    weight_lbs,
    pieces,

    typical_distance_miles,
    actual_distance_miles,
    actual_duration_hours,
    idle_time_hours,
    fuel_gallons_used,
    average_mpg,

    linehaul_revenue,
    fuel_surcharge,
    accessorial_charges,
    total_revenue,
    fuel_price_per_gallon,
    estimated_fuel_cost,
    total_revenue - estimated_fuel_cost             as contribution_after_fuel,

    pickup_scheduled_at,
    pickup_actual_at,
    pickup_minutes_late,
    pickup_detention_minutes,
    pickup_is_on_time,
    delivery_scheduled_at,
    delivery_actual_at,
    delivery_minutes_late,
    delivery_detention_minutes,
    delivery_is_on_time,
    pickup_detention_minutes + delivery_detention_minutes as total_detention_minutes,

    incident_count,
    preventable_incident_count,
    injury_incident_count,
    incident_claim_amount
from {{ ref('int_trips_enriched') }}
