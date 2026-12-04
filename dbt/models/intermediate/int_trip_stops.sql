-- Pickup and delivery events pivoted to one row per trip.
select
    trip_id,
    {%- for stop in ['pickup', 'delivery'] %}
    {%- set t = stop | title %}
    max(facility_id)       filter (where event_type = '{{ t }}') as {{ stop }}_facility_id,
    max(scheduled_at)      filter (where event_type = '{{ t }}') as {{ stop }}_scheduled_at,
    max(actual_at)         filter (where event_type = '{{ t }}') as {{ stop }}_actual_at,
    max(minutes_late)      filter (where event_type = '{{ t }}') as {{ stop }}_minutes_late,
    max(detention_minutes) filter (where event_type = '{{ t }}') as {{ stop }}_detention_minutes,
    bool_or(is_on_time)    filter (where event_type = '{{ t }}') as {{ stop }}_is_on_time{{ "," if not loop.last }}
    {%- endfor %}
from {{ ref('stg_delivery_events') }}
group by trip_id
