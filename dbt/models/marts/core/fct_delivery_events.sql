-- Grain: one row per stop event (pickup or delivery).
{%- set unk = "'" ~ var('unknown_key') ~ "'" %}
select
    events.event_id,
    events.trip_id,
    events.load_id,
    trips.customer_id,
    trips.route_id,
    coalesce(trips.driver_id, {{ unk }})            as driver_id,
    events.facility_id,
    events.event_type,
    events.scheduled_at,
    events.actual_at,
    events.scheduled_at::date                       as event_date,
    events.minutes_late,
    events.detention_minutes,
    events.is_on_time
from {{ ref('stg_delivery_events') }} as events
inner join {{ ref('int_trips_enriched') }} as trips using (trip_id)
