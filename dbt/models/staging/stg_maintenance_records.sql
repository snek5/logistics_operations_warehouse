select
    maintenance_id,
    truck_id,
    maintenance_date,
    maintenance_type,
    service_description,
    facility_location,
    odometer_reading,
    labor_hours::numeric(8, 2)                      as labor_hours,
    downtime_hours::numeric(8, 2)                   as downtime_hours,
    {{ money('labor_cost') }}                       as labor_cost,
    {{ money('parts_cost') }}                       as parts_cost,
    {{ money('total_cost') }}                       as total_cost
from {{ source('raw', 'maintenance_records') }}
