-- Source-system aggregate, kept for reconciliation against mart_fleet.
select
    truck_id,
    month                                           as month_start_date,
    trips_completed,
    total_miles,
    {{ money('total_revenue') }}                    as linehaul_revenue,
    average_mpg::numeric(6, 2)                      as average_mpg,
    maintenance_events,
    {{ money('maintenance_cost') }}                 as maintenance_cost,
    downtime_hours::numeric(8, 2)                   as downtime_hours,
    utilization_rate::numeric(6, 3)                 as utilization_rate
from {{ source('raw', 'truck_utilization_metrics') }}
