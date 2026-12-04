-- Grain: one row per maintenance record.
select
    maintenance_id,
    truck_id,
    maintenance_date,
    maintenance_type,
    service_description,
    facility_location,
    odometer_reading,
    labor_hours,
    downtime_hours,
    labor_cost,
    parts_cost,
    total_cost
from {{ ref('stg_maintenance_records') }}
