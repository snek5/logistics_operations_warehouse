-- PII (license_number, date_of_birth) intentionally excluded.
select
    driver_id,
    driver_name,
    first_name,
    last_name,
    employment_status,
    is_active,
    hire_date,
    termination_date,
    round(((coalesce(termination_date, '{{ var("as_of_date") }}'::date) - hire_date) / 365.25)::numeric, 1) as tenure_years,
    years_experience,
    cdl_class,
    license_state,
    home_terminal
from {{ ref('stg_drivers') }}

union all

select
    '{{ var("unknown_key") }}', 'Unassigned', null, null, 'Unknown', false,
    null, null, null, null, null, null, null
