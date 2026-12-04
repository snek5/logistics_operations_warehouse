-- Grain: purchase state x month. Actual fuel card spend and pricing.
select
    location_state,
    date_trunc('month', purchase_date)::date        as month_start_date,
    count(*)                                        as purchases,
    count(distinct truck_id)                        as trucks,
    sum(gallons)                                    as gallons,
    sum(total_cost)                                 as fuel_spend,
    round(sum(total_cost) / nullif(sum(gallons), 0), 3) as avg_price_per_gallon,
    min(price_per_gallon)                           as min_price_per_gallon,
    max(price_per_gallon)                           as max_price_per_gallon
from {{ ref('fct_fuel_purchases') }}
group by 1, 2
