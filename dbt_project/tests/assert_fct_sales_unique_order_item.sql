-- Fails if order_id + order_item_id (the declared grain of fct_sales) is not unique.
select
    order_id,
    order_item_id,
    count(*) as row_count
from {{ ref('fct_sales') }}
group by order_id, order_item_id
having count(*) > 1
