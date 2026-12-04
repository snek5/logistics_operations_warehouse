select
    route_id,
    origin_city,
    origin_state,
    destination_city,
    destination_state,
    origin_city || ', ' || origin_state
        || ' → ' || destination_city || ', ' || destination_state as lane,
    typical_distance_miles,
    base_rate_per_mile::numeric(8, 4)               as base_rate_per_mile,
    fuel_surcharge_rate::numeric(8, 4)              as fuel_surcharge_rate,
    typical_transit_days
from {{ source('raw', 'routes') }}
