-- driver_id / truck_id / trailer_id are NULL on ~2% of trips (unassigned in source).
select
    trip_id,
    load_id,
    driver_id,
    truck_id,
    trailer_id,
    dispatch_date,
    trip_status,
    actual_distance_miles,
    actual_duration_hours::numeric(8, 2)            as actual_duration_hours,
    idle_time_hours::numeric(8, 2)                  as idle_time_hours,
    fuel_gallons_used::numeric(10, 2)               as fuel_gallons_used,
    average_mpg::numeric(6, 2)                      as average_mpg
from {{ source('raw', 'trips') }}
