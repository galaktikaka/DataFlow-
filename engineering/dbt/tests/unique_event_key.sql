select workspace_id, pipeline_id, event_id
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, event_id
having count() > 1
