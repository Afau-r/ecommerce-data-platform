# Contexto de negocio — ecommerce-data-platform

## El negocio

E-commerce brasileño que vende productos online a clientes en distintos estados de
Brasil, a través de un marketplace con múltiples vendedores (sellers). Basado en el
dataset público **Olist** (ver [Fuente de datos](#fuente-de-datos-y-procedencia)).

## Preguntas analíticas que el proyecto debe responder

- ¿Cuál es la evolución de ventas por mes?
- ¿Qué productos son más rentables (no solo los que más se venden)?
- ¿Qué clientes son recurrentes y cuánto compran a lo largo del tiempo?
- ¿Cuál es el ticket medio, global y por estado (`customer_state`)?
- ¿Cómo varía el rendimiento (ventas, cancelaciones) por estado?
- ¿Qué porcentaje de pedidos se cancelan y por qué patrón (producto, estado, método de pago)?

## Entidades principales

| Entidad | Descripción | Grano (1 fila = ...) |
|---|---|---|
| `customers` | Clientes registrados | 1 cliente |
| `orders` | Pedidos realizados | 1 pedido |
| `order_items` | Líneas de producto dentro de un pedido | 1 producto dentro de 1 pedido |
| `products` | Catálogo de productos | 1 producto |
| `payments` | Pagos asociados a pedidos | 1 pago (un pedido puede tener 1+ pagos) |

## Métricas de negocio objetivo

- **Ventas totales** (€) por mes / país / producto
- **Ticket medio** (revenue / nº pedidos)
- **Tasa de cancelación** (pedidos cancelados / pedidos totales)
- **Clientes recurrentes** (clientes con >1 pedido) y su % sobre el total
- **Margen o rentabilidad por producto** (si el dataset trae coste; si no, se documenta como limitación)

## Fuente de datos y procedencia

- **Dataset**: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle).
- **Descargado**: 2026-07-24, vía descarga manual (zip) desde Kaggle.
- **Alcance para Milestone 1** — de las 9 tablas del dataset original, usamos solo:
  - `olist_customers_dataset.csv` → `customers`
  - `olist_orders_dataset.csv` → `orders`
  - `olist_order_items_dataset.csv` → `order_items`
  - `olist_products_dataset.csv` → `products`
  - `olist_order_payments_dataset.csv` → `payments`
  - `product_category_name_translation.csv` → traducción de categorías (EN)
- **Fuera de alcance por ahora**: `olist_geolocation_dataset.csv`, `olist_order_reviews_dataset.csv`,
  `olist_sellers_dataset.csv`. No son necesarios para las preguntas analíticas definidas arriba;
  se podrán incorporar en una iteración futura (p. ej. análisis de reseñas o geolocalización de envíos).

## Capas de datos (de dónde viene cada dato)

| Capa | Qué contiene | Dónde vive |
|---|---|---|
| **Origen (source)** | CSVs tal cual se descargan, sin tocar | `data/raw/` (fuera de dbt) |
| **RAW** | Los mismos datos de origen cargados en DuckDB, sin lógica de negocio | tablas `raw_*` en DuckDB |
| **Staging (dbt)** | Renombrado, tipado y limpieza básica, 1:1 con el origen | `stg_*` |
| **Intermediate (dbt)** | Joins y lógica de preparación | `int_*` |
| **Marts (dbt)** | Tablas finales orientadas a negocio (star schema) | `fct_sales`, `dim_customers`, `dim_products`, `dim_date` |

---

*Validado 2026-07-24 tras confirmar el dataset (Olist). Fase 1 cerrada.*
