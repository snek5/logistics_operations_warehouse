select
    truck_id,
    unit_number,
    make,
    model_year,
    extract(year from '{{ var("as_of_date") }}'::date)::int - model_year as truck_age_years,
    vin,
    fuel_type,
    tank_capacity_gallons,
    acquisition_date,
    acquisition_mileage,
    truck_status,
    home_terminal
from {{ ref('stg_trucks') }}

union all

select
    '{{ var("unknown_key") }}', null, 'Unassigned', null, null, null, null,
    null, null, null, 'Unknown', null
