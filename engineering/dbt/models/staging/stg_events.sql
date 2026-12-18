select *
from {{ source('silver', 'silver_events') }} final
