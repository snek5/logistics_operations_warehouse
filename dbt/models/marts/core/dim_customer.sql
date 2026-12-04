select
    customer_id,
    customer_name,
    customer_type,
    primary_freight_type,
    account_status,
    is_active,
    credit_terms_days,
    contract_start_date,
    annual_revenue_potential
from {{ ref('stg_customers') }}
