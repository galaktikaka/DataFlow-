select workspace_id, pipeline_id, toDate(event_time) as day,
    countIf(event_type = 'sale') as sale_events,
    sumIf(quantity,
    event_type = 'sale') as units
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
