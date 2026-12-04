-- driver_monthly_performance (built from trips) must match the source system's
-- driver_monthly_metrics. Tolerances absorb the source's rounding of averages.
select
    coalesce(m.driver_id, s.driver_id)              as driver_id,
    coalesce(m.month_start_date, s.month_start_date) as month_start_date
from {{ ref('driver_monthly_performance') }} as m
full outer join {{ ref('stg_driver_monthly_metrics') }} as s
    using (driver_id, month_start_date)
where m.driver_id is null
   or s.driver_id is null
   or m.trips_completed <> s.trips_completed
   or m.total_miles <> s.total_miles
   or abs(m.linehaul_revenue - s.linehaul_revenue) > 0.05
   or abs(m.total_fuel_gallons - s.total_fuel_gallons) > 0.2
   or abs(m.average_mpg - s.average_mpg) > 0.011
   or abs(m.average_idle_hours - s.average_idle_hours) > 0.11
   or abs(m.on_time_delivery_rate - s.on_time_delivery_rate) > 0.0011
