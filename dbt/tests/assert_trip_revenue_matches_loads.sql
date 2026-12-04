-- Guard against fan-out/drop: total revenue in fct_trips equals total booked in stg_loads.
select 1
from (select sum(total_revenue) as r from {{ ref('fct_trips') }}) as f
cross join (select sum(total_revenue) as r from {{ ref('stg_loads') }}) as l
where f.r <> l.r
