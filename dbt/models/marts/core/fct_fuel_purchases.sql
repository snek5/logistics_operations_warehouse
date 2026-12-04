-- Grain: one row per fuel card transaction. fuel_card_number intentionally excluded.
{%- set unk = "'" ~ var('unknown_key') ~ "'" %}
select
    fuel_purchase_id,
    trip_id,
    coalesce(truck_id, {{ unk }})                   as truck_id,
    coalesce(driver_id, {{ unk }})                  as driver_id,
    purchased_at,
    purchase_date,
    location_city,
    location_state,
    gallons,
    price_per_gallon,
    total_cost
from {{ ref('stg_fuel_purchases') }}
