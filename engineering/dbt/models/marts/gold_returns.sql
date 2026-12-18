select workspace_id, pipeline_id, toDate(event_time) as day,
    countIf(event_type = 'return') as return_events,
    sumIf(amount_cents,
    event_type = 'return') as returned_cents
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
