select workspace_id, pipeline_id, toDate(event_time) as day,
    sumIf(amount_cents,
    event_type = 'sale') as gross_cents,
    sumIf(amount_cents,
    event_type = 'return') as returned_cents,
    toInt64(gross_cents) - toInt64(returned_cents) as net_cents
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
