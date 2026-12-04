-- Source `revenue` is linehaul only; surcharge and accessorials are separate charges.
select
    load_id,
    customer_id,
    route_id,
    load_date,
    load_type,
    booking_type,
    load_status,
    weight_lbs,
    pieces,
    {{ money('revenue') }}                          as linehaul_revenue,
    {{ money('fuel_surcharge') }}                   as fuel_surcharge,
    {{ money('accessorial_charges') }}              as accessorial_charges,
    {{ money('revenue + fuel_surcharge + accessorial_charges') }} as total_revenue
from {{ source('raw', 'loads') }}
