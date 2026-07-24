with date_bounds as (
    select
        min(cast(order_purchase_at as date)) as min_date,
        max(cast(order_purchase_at as date)) as max_date
    from {{ ref('stg_orders') }}
),

date_spine as (
    select date_day
    from date_bounds,
         generate_series(date_bounds.min_date, date_bounds.max_date, interval 1 day) as t(date_day)
)

select
    date_day,
    extract(year from date_day) as year,
    extract(quarter from date_day) as quarter,
    extract(month from date_day) as month,
    strftime(date_day, '%B') as month_name,
    extract(day from date_day) as day_of_month,
    extract(dow from date_day) as day_of_week,
    strftime(date_day, '%A') as day_name,
    extract(dow from date_day) in (0, 6) as is_weekend
from date_spine
order by date_day
