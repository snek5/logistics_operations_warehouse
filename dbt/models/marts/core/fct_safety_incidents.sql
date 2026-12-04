-- Grain: one row per safety incident.
{%- set unk = "'" ~ var('unknown_key') ~ "'" %}
select
    incidents.incident_id,
    incidents.trip_id,
    coalesce(incidents.truck_id, {{ unk }})         as truck_id,
    coalesce(incidents.driver_id, {{ unk }})        as driver_id,
    trips.customer_id,
    trips.route_id,
    incidents.occurred_at,
    incidents.incident_date,
    incidents.incident_type,
    incidents.description,
    incidents.location_city,
    incidents.location_state,
    incidents.is_at_fault,
    incidents.is_injury,
    incidents.is_preventable,
    incidents.vehicle_damage_cost,
    incidents.cargo_damage_cost,
    incidents.claim_amount
from {{ ref('stg_safety_incidents') }} as incidents
inner join {{ ref('int_trips_enriched') }} as trips using (trip_id)
