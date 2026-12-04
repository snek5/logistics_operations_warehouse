select
    incident_id,
    trip_id,
    truck_id,
    driver_id,
    incident_date                                   as occurred_at,
    incident_date::date                             as incident_date,
    incident_type,
    description,
    location_city,
    location_state,
    at_fault_flag                                   as is_at_fault,
    injury_flag                                     as is_injury,
    preventable_flag                                as is_preventable,
    {{ money('vehicle_damage_cost') }}              as vehicle_damage_cost,
    {{ money('cargo_damage_cost') }}                as cargo_damage_cost,
    {{ money('claim_amount') }}                     as claim_amount
from {{ source('raw', 'safety_incidents') }}
