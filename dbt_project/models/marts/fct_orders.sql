with orders as (
    select * from {{ ref('stg_orders') }}
),

payments as (
    select * from {{ ref('int_payments_aggregated') }}
),

order_items_aggregated as (
    select
        order_id,
        count(*) as num_items,
        sum(price + freight_value) as total_revenue
    from {{ ref('stg_order_items') }}
    group by order_id
)

select
    orders.order_id,
    orders.customer_id,
    orders.order_status,
    cast(orders.order_purchase_at as date) as order_purchase_date,
    payments.primary_payment_type,
    coalesce(order_items_aggregated.num_items, 0) as num_items,
    coalesce(order_items_aggregated.total_revenue, 0) as total_revenue
from orders
left join payments
    on orders.order_id = payments.order_id
left join order_items_aggregated
    on orders.order_id = order_items_aggregated.order_id
