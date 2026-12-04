select
    facility_id,
    facility_name,
    facility_type,
    city,
    state,
    latitude::numeric(9, 6)                         as latitude,
    longitude::numeric(9, 6)                        as longitude,
    dock_doors,
    operating_hours
from {{ source('raw', 'facilities') }}
