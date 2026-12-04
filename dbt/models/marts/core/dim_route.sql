select
    route_id,
    lane,
    origin_city,
    origin_state,
    destination_city,
    destination_state,
    typical_distance_miles,
    typical_transit_days,
    base_rate_per_mile,
    fuel_surcharge_rate
from {{ ref('stg_routes') }}
