"""Generate a small, referentially-consistent sample of the raw data for CI.

CI can't access the real (gitignored, third-party licensed) Kaggle CSVs, so this
derives a small fixture set from the already-ingested local ecommerce.duckdb,
preserving foreign keys so relationship tests still pass against it.
"""

from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "ecommerce.duckdb"
FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"

SAMPLE_ORDER_COUNT = 200


def generate_fixtures() -> None:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    con.execute(f"""
        CREATE TEMP TABLE sample_orders AS
        SELECT * FROM raw_orders LIMIT {SAMPLE_ORDER_COUNT}
    """)

    # Filenames match ingestion/load_data.py's TABLES mapping exactly — these
    # fixtures get copied straight into data/raw/ in CI and read by the same
    # unmodified ingestion script used locally.
    exports = {
        "olist_orders_dataset.csv": "SELECT * FROM sample_orders",
        "olist_customers_dataset.csv": """
            SELECT * FROM raw_customers
            WHERE customer_id IN (SELECT customer_id FROM sample_orders)
        """,
        "olist_order_items_dataset.csv": """
            SELECT * FROM raw_order_items
            WHERE order_id IN (SELECT order_id FROM sample_orders)
        """,
        "olist_order_payments_dataset.csv": """
            SELECT * FROM raw_payments
            WHERE order_id IN (SELECT order_id FROM sample_orders)
        """,
        "olist_products_dataset.csv": """
            SELECT * FROM raw_products
            WHERE product_id IN (
                SELECT DISTINCT product_id FROM raw_order_items
                WHERE order_id IN (SELECT order_id FROM sample_orders)
            )
        """,
        "product_category_name_translation.csv": "SELECT * FROM raw_product_category_translation",
    }

    for filename, query in exports.items():
        csv_path = FIXTURES_DIR / filename
        con.execute(f"COPY ({query}) TO '{csv_path.as_posix()}' (HEADER, DELIMITER ',')")
        row_count = con.execute(f"SELECT COUNT(*) FROM ({query})").fetchone()[0]
        print(f"Wrote {filename}: {row_count} rows")

    con.close()


if __name__ == "__main__":
    generate_fixtures()
