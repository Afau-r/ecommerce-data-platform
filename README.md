# ecommerce-data-platform

A hands-on Data Engineering / Analytics Engineering learning project: an end-to-end local data platform for a Brazilian e-commerce marketplace, from raw CSVs to a tested, documented dbt star schema.

This is project 1 of a portfolio series aimed at mastering the modern data engineering stack: Python, SQL, DuckDB, dbt, Airflow, Docker and GitHub Actions.

**Status: Milestone 1 complete** — Python ingestion → DuckDB → dbt (staging/intermediate/marts) → tests → documentation, all working end to end locally. Airflow, Docker, CI/CD and cloud are deliberately out of scope until this local foundation is solid (see [Roadmap](#roadmap)).

## Business context

Full business context, analytical questions and data provenance are documented in [`docs/business_context.md`](docs/business_context.md) (written in Spanish).

In short: an e-commerce marketplace based on the public [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), used to answer questions like monthly sales evolution, product profitability, repeat customers, average ticket by state, and order cancellation patterns.

## Architecture

```
data/raw/*.csv
      │  Python (ingestion/load_data.py) — extract & load only, no business logic
      ▼
DuckDB: raw_* tables
      │  dbt
      ▼
staging (stg_*)        1:1 with source, renamed/typed/cleaned
      ▼
intermediate (int_*)   joins, aggregation, grain resolution
      ▼
marts                  star schema: fct_sales, dim_customers, dim_products, dim_date
```

The split is deliberate: Python only ever does Extract + Load (CSV → DuckDB, idempotent, no transformation). Every transformation from that point on is SQL inside dbt — the classic ELT pattern.

## Star schema

```
              dim_customers
                    │
dim_date  ──── fct_sales ──── dim_products
```

`fct_sales` is grained at **1 row = 1 product line within 1 order** (matching `order_items`), with `price` and `freight_value` as additive measures. It deliberately does *not* carry the raw payment total, to avoid double-counting when a payment gets joined onto multiple item lines of the same order — see [Key design decisions](#key-design-decisions).

## Key design decisions

A few non-obvious calls worth knowing about, in case anything looks unusual:

- **Grain-first modeling**: `payments` is 1+ rows per order, `order_items` is 1+ rows per order — joining them directly causes row fan-out (duplicated amounts). `int_payments_aggregated` resolves this to 1 row per order *before* it ever reaches `fct_sales`.
- **Money as `decimal(10,2)`, never `float`** — floating point accumulates rounding errors on aggregation; not acceptable for currency.
- **`customer_id` ≠ real customer identity.** Olist issues a new `customer_id` per order for privacy; the stable person-level identifier is `customer_unique_id`. Documented directly on the column so "repeat customer" analysis doesn't silently use the wrong key.
- **`source()` vs `ref()`**: `source()` points at the `raw_*` tables (created by Python, outside dbt); `ref()` points at other dbt models. This is what gives dbt its automatic dependency graph / lineage.
- **Materialization**: staging and intermediate are `view`s (always fresh, cheap); marts are `table`s (what BI/analysts query, worth persisting).
- **Testing**: 49 tests total — generic tests (`not_null`, `unique`, `accepted_values`, `relationships`) declared in YAML per layer, plus one singular test (`tests/assert_fct_sales_unique_order_item.sql`) enforcing the fact table's composite-key grain, which generic tests can't express on their own.

## Getting started

Requires Python 3.12+ and no other local dependencies (DuckDB and dbt run entirely from the venv).

```bash
git clone <this-repo>
cd ecommerce-data-platform

python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash; use .venv\Scripts\Activate.ps1 for PowerShell
pip install -r requirements.txt
```

Download the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and place the 6 CSVs listed in [`docs/business_context.md`](docs/business_context.md) under `data/raw/`.

```bash
python ingestion/load_data.py      # loads CSVs into ecommerce.duckdb as raw_* tables
```

dbt needs a `profiles.yml` (kept outside the repo by convention, since it's machine-specific). Create `~/.dbt/profiles.yml`:

```yaml
dbt_project:
  outputs:
    dev:
      type: duckdb
      path: ../ecommerce.duckdb
      threads: 1
  target: dev
```

Then:

```bash
cd dbt_project
dbt build          # runs all models + all tests
dbt docs generate && dbt docs serve   # browsable docs + lineage graph
```

## Project structure

```
ecommerce-data-platform/
├── data/
│   ├── raw/                    # source CSVs (gitignored)
│   └── processed/
├── ingestion/
│   └── load_data.py             # Python: CSV → DuckDB raw_* tables
├── dbt_project/
│   ├── models/
│   │   ├── staging/              # stg_*, 1:1 with sources, + _staging__models.yml (docs/tests)
│   │   ├── intermediate/         # int_*, joins & grain resolution
│   │   └── marts/                # fct_sales, dim_*, + _marts__models.yml (docs/tests)
│   └── tests/                    # singular tests
├── docs/
│   └── business_context.md
└── README.md
```

## Roadmap

Progress follows an 11-phase roadmap, gated at **Milestone 1**.

| Phase | Goal | Status |
|---|---|---|
| 1 | Define business problem & entities | ✅ Done |
| 2 | Source and prepare data | ✅ Done |
| 3 | Repo & dev environment | ✅ Done |
| 4 | Ingestion + RAW layer (Python → DuckDB) | ✅ Done |
| 5 | Create dbt project | ✅ Done |
| 6 | Model staging / intermediate / marts | ✅ Done |
| 7 | Tests, documentation, lineage | ✅ Done |
| 8 | Orchestrate with Airflow | ⬜ Next |
| 9 | Containerize with Docker | ⬜ Not started |
| 10 | Git workflow & CI/CD | ⬜ Not started |
| 11 | Evolve towards cloud | ⬜ Not started |

## Data source

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle). Raw files are not committed to this repository — see [`docs/business_context.md`](docs/business_context.md) for full provenance and scope.
