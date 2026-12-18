select workspace_id, pipeline_id, toDate(event_time) as day, product_id,
    countIf(event_type = 'view') as views,
    sumIf(quantity,
    event_type = 'sale') as units_sold
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day, product_id
