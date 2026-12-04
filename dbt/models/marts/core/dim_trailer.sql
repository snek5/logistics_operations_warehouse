select
    trailer_id,
    trailer_number,
    trailer_type,
    length_feet,
    model_year,
    vin,
    acquisition_date,
    trailer_status,
    current_location
from {{ ref('stg_trailers') }}

union all

select
    '{{ var("unknown_key") }}', null, 'Unassigned', null, null, null, null, 'Unknown', null
