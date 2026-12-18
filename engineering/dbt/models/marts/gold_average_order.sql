select workspace_id, pipeline_id, toDate(event_time) as day,
    sumIf(amount_cents,
    event_type = 'sale') as sales_cents,
    uniqExactIf(order_id,
    event_type = 'sale') as orders,
    if(orders = 0,
    0,
    sales_cents / orders) as average_cents
from {{ ref('stg_events') }}
group by workspace_id, pipeline_id, day
