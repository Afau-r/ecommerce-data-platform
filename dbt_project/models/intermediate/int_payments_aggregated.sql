with payments as (
    select * from {{ ref('stg_payments') }}
),

payments_aggregated as (
    select
        order_id,
        sum(payment_value) as total_payment_value,
        count(*) as payment_count,
        max(payment_installments) as max_installments
    from payments
    group by order_id
),

primary_payment as (
    select
        order_id,
        payment_type as primary_payment_type
    from payments
    qualify row_number() over (
        partition by order_id
        order by payment_value desc, payment_sequential asc
    ) = 1
)

select
    payments_aggregated.order_id,
    payments_aggregated.total_payment_value,
    payments_aggregated.payment_count,
    payments_aggregated.max_installments,
    primary_payment.primary_payment_type
from payments_aggregated
left join primary_payment
    on payments_aggregated.order_id = primary_payment.order_id
