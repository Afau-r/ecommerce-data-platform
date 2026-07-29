from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"

default_args = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="ecommerce_pipeline",
    description="Load raw Olist CSVs into DuckDB, then run dbt build (models + tests).",
    default_args=default_args,
    schedule="@daily",
    start_date=datetime(2026, 7, 24),
    catchup=False,
    tags=["ecommerce-data-platform"],
) as dag:

    run_ingestion = BashOperator(
        task_id="run_ingestion",
        bash_command=f"cd {PROJECT_DIR} && python ingestion/load_data.py",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {PROJECT_DIR}/dbt_project && dbt build",
    )

    run_ingestion >> dbt_build
