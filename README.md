# ecommerce-data-platform

A hands-on Data Engineering / Analytics Engineering learning project: an end-to-end local data platform for a Brazilian e-commerce marketplace, from raw CSVs to a tested, documented dbt star schema.

This is project 1 of a portfolio series aimed at mastering the modern data engineering stack: Python, SQL, DuckDB, dbt, Airflow, Docker and GitHub Actions.

**Status: phases 1-10 complete** — Python ingestion → DuckDB → dbt (staging/intermediate/marts) → tests → documentation, orchestrated with Airflow, containerized, and every change to `main` gated by a required GitHub Actions check (`dbt build` against sampled fixture data). Only cloud migration (phase 11) is still out of scope (see [Roadmap](#roadmap)).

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
- **Testing**: 60 tests total — generic tests (`not_null`, `unique`, `accepted_values`, `relationships`) declared in YAML per layer, plus one singular test (`tests/assert_fct_sales_unique_order_item.sql`) enforcing the fact table's composite-key grain, which generic tests can't express on their own.
- **`fct_orders` exists alongside `fct_sales`** because they answer different business questions at different grains. `fct_sales` is built from `order_items`, so any order with zero items (e.g. canceled before a product was recorded) is invisible in it — this silently under-counted cancellations by ~20% before `fct_orders` (built from `stg_orders` directly, preserving every order) fixed it. A Kimball "family of fact tables": same business process, different grain per question.
- **DuckDB's single-writer lock is a real constraint once more than one process touches the same `.duckdb` file** — running `dbt` locally and inside a container against the same bind-mounted file at the same time throws `Conflicting lock`. Only one process (local venv *or* container) should hold it at a time.
- **Airflow's image-wide dependency constraints file isn't always safe to apply to unrelated packages.** Pinning `dbt-duckdb`/`duckdb` against Airflow's own constraints file (meant to protect Airflow's internal dependencies) created an unsatisfiable version conflict — dropped the constraint for this project's own requirements instead.
- **Two separate Dockerfiles, not one.** `Dockerfile.airflow` (the full `apache/airflow` image) and `Dockerfile.pipeline` (a lightweight `python:3.11-slim` image) serve different runtimes with different needs — bundling the pipeline's dependencies only into the Airflow image would work, but conflates "the orchestrator" with "the thing being orchestrated." The `pipeline` service can build and run standalone, with zero Airflow overhead.
- **A missing `.dockerignore` broke a build outright**, not just slowed it down: without one, the build context included `airflow/logs/`, which contains a symlink Airflow generates internally that Docker's tar-based context transfer couldn't checksum across the Windows/WSL2 boundary. Excluding `.venv/`, logs, raw CSVs and DuckDB files fixed both the error and a 550MB+/8-minute build context.
- **CI runs against a derived sample, never the real licensed dataset** — the fixture generator preserves foreign keys (same order IDs across orders/items/payments) specifically so `relationships` tests still pass against a fraction of the data, not just `not_null`/`unique`.
- **"Require approvals" branch protection would have locked out a solo-maintainer repo** — with no other collaborator able to approve, every PR would be permanently unmergeable. Required status checks (the CI check) enforce quality without needing a second person.

## Orchestration (Airflow)

**What Airflow does here, and what it doesn't**: Python and dbt still do all the actual work (extract/load, transform). Airflow does none of that — it only decides *when* and *in what order* those two steps run, and watches whether they succeeded. Before this, running the pipeline meant typing `python ingestion/load_data.py` then `dbt build` yourself, in that order, whenever you remembered to. The DAG (`airflow/dags/ecommerce_pipeline_dag.py`) replaces that manual sequencing with:

- **Guaranteed ordering**: `dbt_build` cannot start until `run_ingestion` finishes successfully (`run_ingestion >> dbt_build`).
- **Automatic retries**: each task retries twice (5 min apart) before being marked failed, instead of failing silently.
- **A schedule** (`@daily`) and a run history — in a real setting with a live/incremental data source, this is what keeps the warehouse fresh without a human remembering to run anything.

Honest caveat: the Olist dataset is a static one-time download, so the daily schedule has no real effect *on this project's data* — there's nothing new to ingest each day. The point of this phase was to learn the orchestration pattern (dependencies, retries, observability) so it's ready to plug into a live source later, not because this specific pipeline needed automating.

**Running it**: Airflow is packaged via Docker Compose (`docker-compose.yaml` + `Dockerfile.airflow`, extending the official `apache/airflow` image with this project's Python dependencies) — Airflow doesn't run natively on Windows, so this also sidesteps needing WSL2 for it directly.

```bash
docker compose up -d
```

Then open `http://localhost:8080` (`admin` / `admin`) to see and trigger the `ecommerce_pipeline` DAG.

**On resource-constrained machines**: running Postgres + the Airflow scheduler + the webserver's gunicorn workers concurrently needs meaningfully more RAM/CPU than a typical 8GB laptop has to spare — the webserver can time out on boot (`No response from gunicorn master`) even after cutting worker count and raising the timeout. If that happens, the DAG logic can still be fully validated without the webserver, using Airflow's own CLI test runner in a disposable container:

```bash
docker compose stop airflow-webserver airflow-scheduler
docker compose run --rm airflow-webserver airflow dags test ecommerce_pipeline 2026-07-29
```

This runs both tasks synchronously in one process and prints the full log to the terminal — the same DAG, same code path, without needing gunicorn or a persistent scheduler loop.

## Containerized pipeline (no Airflow required)

The `pipeline` service (`Dockerfile.pipeline`) reproduces the full pipeline — ingestion + `dbt build` — in an isolated, lightweight container, independent of Airflow entirely. This is what actually satisfies reproducibility: anyone can run this without standing up Postgres, a webserver, or a scheduler.

```bash
docker compose run --rm pipeline
```

Both the Airflow containers and this one use the same `dbt_profiles/profiles.yml`, mounted read-only relative to wherever each container puts the project — no duplicated config.

## Git workflow & CI/CD

All changes land on `main` through a Pull Request — direct pushes to `main` are blocked by a GitHub branch protection rule, and merging is blocked until the CI check passes.

**CI** (`.github/workflows/dbt-ci.yml`) runs on every push/PR: installs dependencies, loads a small sampled dataset, runs the ingestion script, then `dbt build`. If any model or test fails, the check fails and the PR can't be merged (verified deliberately — see [Key design decisions](#key-design-decisions)).

**Why sampled fixture data, not the real dataset**: the real CSVs are gitignored (third-party, licensed via Kaggle) and Actions runners start with an empty checkout — there's nothing for `dbt build` to run against otherwise. `scripts/generate_ci_fixtures.py` derives ~200 orders and every referentially-linked row (customers, items, payments, products) from the local `ecommerce.duckdb`, committed under `tests/fixtures/`. Regenerate it after any schema change to the raw tables.

```bash
python scripts/generate_ci_fixtures.py
```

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
│   │   └── marts/                # fct_sales, fct_orders, dim_*, + _marts__models.yml (docs/tests)
│   └── tests/                    # singular tests
├── airflow/
│   └── dags/
│       └── ecommerce_pipeline_dag.py   # run_ingestion >> dbt_build
├── dbt_profiles/
│   └── profiles.yml                # shared dbt profile (Airflow + standalone pipeline)
├── Dockerfile.airflow             # apache/airflow image + this project's Python deps
├── Dockerfile.pipeline            # lightweight standalone image: ingestion + dbt build
├── .dockerignore
├── docker-compose.yaml            # postgres + airflow (webserver/scheduler) + pipeline
├── .github/
│   └── workflows/
│       └── dbt-ci.yml              # CI: ingestion + dbt build against fixture data
├── scripts/
│   └── generate_ci_fixtures.py     # derives tests/fixtures/ from local ecommerce.duckdb
├── tests/
│   └── fixtures/                   # small, FK-consistent CSV sample used only by CI
├── docs/
│   └── business_context.md
├── agents/                        # parallel track: agentic AI tooling over this platform, see agents/README.md
└── README.md
```

## Agents track

A parallel track exploring how agentic AI tooling integrates with this platform (MCP server over the marts, an NL-to-SQL agent, a data quality agent) — separate from the core 11-phase roadmap below. See [`agents/README.md`](agents/README.md).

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
| 8 | Orchestrate with Airflow | ✅ Done |
| 9 | Containerize with Docker | ✅ Done |
| 10 | Git workflow & CI/CD | ✅ Done |
| 11 | Evolve towards cloud | ⬜ Not started |

## Data source

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle). Raw files are not committed to this repository — see [`docs/business_context.md`](docs/business_context.md) for full provenance and scope.
