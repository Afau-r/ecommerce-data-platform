"""Load raw Olist CSVs into DuckDB as raw_* tables (no business logic, 1:1 with source)."""

import logging
from pathlib import Path

import duckdb

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
DB_PATH = PROJECT_ROOT / "ecommerce.duckdb"

TABLES = {
    "raw_customers": "olist_customers_dataset.csv",
    "raw_orders": "olist_orders_dataset.csv",
    "raw_order_items": "olist_order_items_dataset.csv",
    "raw_products": "olist_products_dataset.csv",
    "raw_payments": "olist_order_payments_dataset.csv",
    "raw_product_category_translation": "product_category_name_translation.csv",
}


def load_raw_tables() -> None:
    con = duckdb.connect(str(DB_PATH))
    try:
        for table_name, csv_filename in TABLES.items():
            csv_path = RAW_DIR / csv_filename
            if not csv_path.exists():
                raise FileNotFoundError(f"Source file not found: {csv_path}")

            con.execute(
                f"CREATE OR REPLACE TABLE {table_name} AS "
                f"SELECT * FROM read_csv_auto(?)",
                [str(csv_path)],
            )
            row_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            logger.info("Loaded %s from %s (%d rows)", table_name, csv_filename, row_count)
    finally:
        con.close()


if __name__ == "__main__":
    load_raw_tables()
