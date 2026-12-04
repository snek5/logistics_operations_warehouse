-- Safety incidents rolled up to trip.
select
    trip_id,
    count(*)                                        as incident_count,
    count(*) filter (where is_preventable)          as preventable_incident_count,
    count(*) filter (where is_injury)               as injury_incident_count,
    sum(claim_amount)                               as incident_claim_amount
from {{ ref('stg_safety_incidents') }}
group by trip_id
