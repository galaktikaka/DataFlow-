select workspace_id, pipeline_id, toDate(event_time) as day,
    uniqExact(session_id) as sessions,
    uniqExactIf(session_id,
    event_type = 'sale') as converted_sessions,
    converted_sessions / sessions as conversion_rate
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
