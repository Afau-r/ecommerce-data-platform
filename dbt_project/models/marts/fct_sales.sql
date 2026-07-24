with order_items as (
    select * from {{ ref('stg_order_items') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
),

payments as (
    select * from {{ ref('int_payments_aggregated') }}
)

select
    order_items.order_id,
    order_items.order_item_id,
    orders.customer_id,
    order_items.product_id,
    cast(orders.order_purchase_at as date) as order_purchase_date,
    orders.order_status,
    payments.primary_payment_type,
    order_items.price,
    order_items.freight_value
from order_items
left join orders
    on order_items.order_id = orders.order_id
left join payments
    on order_items.order_id = payments.order_id
