select
    fuel_purchase_id,
    trip_id,
    truck_id,
    driver_id,
    purchase_date                                   as purchased_at,
    purchase_date::date                             as purchase_date,
    location_city,
    location_state,
    gallons::numeric(10, 2)                         as gallons,
    price_per_gallon::numeric(8, 3)                 as price_per_gallon,
    {{ money('total_cost') }}                       as total_cost,
    fuel_card_number
from {{ source('raw', 'fuel_purchases') }}
