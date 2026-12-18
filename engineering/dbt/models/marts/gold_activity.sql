select workspace_id, pipeline_id, toDate(event_time) as day,
    uniqExact(user_id) as active_users,
    count() as events,
    uniqExact(session_id) as sessions
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
