select event_id
from {{ ref('stg_events') }}
where event_type not in ('view', 'sale', 'return') or currency != 'USD'
