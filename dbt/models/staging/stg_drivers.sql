select
    driver_id,
    first_name,
    last_name,
    first_name || ' ' || last_name                  as driver_name,
    hire_date,
    termination_date,
    employment_status,
    employment_status = 'Active'                    as is_active,
    license_number,
    license_state,
    cdl_class,
    date_of_birth,
    home_terminal,
    years_experience
from {{ source('raw', 'drivers') }}
