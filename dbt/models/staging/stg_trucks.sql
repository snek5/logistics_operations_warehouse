select
    truck_id,
    unit_number,
    make,
    model_year,
    vin,
    acquisition_date,
    acquisition_mileage,
    fuel_type,
    tank_capacity_gallons,
    status                                          as truck_status,
    home_terminal
from {{ source('raw', 'trucks') }}
