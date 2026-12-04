-- is_on_time is the source system's flag; it does not follow a fixed lateness threshold,
-- so minutes_late is provided separately rather than used to re-derive it.
select
    event_id,
    load_id,
    trip_id,
    facility_id,
    event_type,
    scheduled_datetime                              as scheduled_at,
    actual_datetime                                 as actual_at,
    round(extract(epoch from actual_datetime - scheduled_datetime) / 60)::integer as minutes_late,
    detention_minutes,
    on_time_flag                                    as is_on_time,
    location_city,
    location_state
from {{ source('raw', 'delivery_events') }}
