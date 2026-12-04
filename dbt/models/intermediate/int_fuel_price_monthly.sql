-- Fleet-wide volume-weighted pump price per month, used to cost fuel actually burned on trips.
select
    date_trunc('month', purchase_date)::date        as month_start_date,
    sum(gallons)                                    as gallons_purchased,
    sum(total_cost)                                 as fuel_spend,
    round(sum(total_cost) / nullif(sum(gallons), 0), 4) as avg_price_per_gallon
from {{ ref('stg_fuel_purchases') }}
group by 1
