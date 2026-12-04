-- Source-system aggregate, kept for reconciliation against mart_drivers.
select
    driver_id,
    month                                           as month_start_date,
    trips_completed,
    total_miles,
    {{ money('total_revenue') }}                    as linehaul_revenue,
    average_mpg::numeric(6, 2)                      as average_mpg,
    total_fuel_gallons::numeric(12, 2)              as total_fuel_gallons,
    on_time_delivery_rate::numeric(6, 3)            as on_time_delivery_rate,
    average_idle_hours::numeric(8, 2)               as average_idle_hours
from {{ source('raw', 'driver_monthly_metrics') }}
