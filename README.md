# ecommerce-data-platform

A hands-on Data Engineering / Analytics Engineering learning project: build an end-to-end data platform for a Brazilian e-commerce marketplace, from raw CSVs to a dbt-modeled star schema, eventually orchestrated with Airflow, containerized, and validated through CI/CD.

This is project 1 of a portfolio series aimed at mastering the modern data engineering stack: Python, SQL, DuckDB, dbt, Airflow, Docker and GitHub Actions.

## Business context

Full business context, analytical questions and data provenance are documented in [`docs/business_context.md`](docs/business_context.md) (written in Spanish).

In short: an e-commerce marketplace based on the public [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), used to answer questions like monthly sales evolution, product profitability, repeat customers, average ticket by state, and order cancellation patterns.

## Data layers

| Layer | Contains | Lives in |
|---|---|---|
| Source | Raw CSVs, untouched | `data/raw/` (not versioned) |
| RAW | Same source data loaded into DuckDB, no business logic | `raw_*` tables in DuckDB |
| Staging (dbt) | Renamed, typed, basic cleaning, 1:1 with source | `stg_*` |
| Intermediate (dbt) | Joins and prep logic | `int_*` |
| Marts (dbt) | Business-facing star schema | `fct_sales`, `dim_customers`, `dim_products`, `dim_date` |

## Project structure

```
ecommerce-data-platform/
├── data/
│   ├── raw/          # source CSVs (gitignored)
│   └── processed/    # intermediate outputs (gitignored)
├── ingestion/         # Python scripts: load raw data into DuckDB
├── dbt_project/        # dbt models: staging / intermediate / marts
├── notebooks/          # exploration notebooks
├── docs/
│   └── business_context.md
└── README.md
```

## Roadmap

Progress follows an 11-phase roadmap, gated at **Milestone 1**: a working local pipeline (Python → DuckDB → dbt → tests → GitHub) before adding orchestration, containers or cloud.

| Phase | Goal | Status |
|---|---|---|
| 1 | Define business problem & entities | ✅ Done |
| 2 | Source and prepare data | ✅ Data acquired (Olist, 5 tables) |
| 3 | Repo & dev environment | 🔄 In progress |
| 4 | Ingestion + RAW layer (Python → DuckDB) | ⬜ Not started |
| 5 | Create dbt project | ⬜ Not started |
| 6 | Model staging / intermediate / marts | ⬜ Not started |
| 7 | Tests, documentation, lineage | ⬜ Not started |
| 8 | Orchestrate with Airflow | ⬜ Not started |
| 9 | Containerize with Docker | ⬜ Not started |
| 10 | Git workflow & CI/CD | ⬜ Not started |
| 11 | Evolve towards cloud | ⬜ Not started |

## Getting started

Setup instructions (virtual environment, dependencies, how to run ingestion and dbt) will be added here as those pieces are built.

## Data source

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle). Raw files are not committed to this repository — see [`docs/business_context.md`](docs/business_context.md) for full provenance and scope.
