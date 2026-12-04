-- fleet_truck_monthly (built from trips + maintenance) must match the source system's
-- truck_utilization_metrics for every truck-month the source reports.
select
    s.truck_id,
    s.month_start_date
from {{ ref('stg_truck_utilization_metrics') }} as s
left join {{ ref('fleet_truck_monthly') }} as m
    using (truck_id, month_start_date)
where m.truck_id is null
   or m.trips_completed <> s.trips_completed
   or m.total_miles <> s.total_miles
   or abs(m.linehaul_revenue - s.linehaul_revenue) > 0.05
   or abs(m.average_mpg - s.average_mpg) > 0.011
   or m.maintenance_events <> s.maintenance_events
   or abs(m.maintenance_cost - s.maintenance_cost) > 0.05
   or abs(m.downtime_hours - s.downtime_hours) > 0.11
   or m.utilization_rate <> s.utilization_rate
