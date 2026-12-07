from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}

with DAG(
    dag_id="SCD2_snapshots",
    default_args=default_args,
    description="Run dbt snapshots for SCD2",
    schedule="@daily",     # or "@hourly" depending on your needs
    start_date=datetime(2026, 12, 5),
    catchup=False,
    tags=["dbt", "snapshots"],
) as dag:

    dbt_snapshot = BashOperator(
        task_id="dbt_snapshot",
        bash_command="cd /opt/airflow/banking_dbt && dbt snapshot --profiles-dir /opt/airflow/banking_dbt"
        )
    dbt_run_marts = BashOperator(
        task_id="dbt_run_marts",
        bash_command="cd /opt/airflow/banking_dbt && dbt run --select marts --profiles-dir /opt/airflow/banking_dbt"
    )
    dbt_run_tests = BashOperator(
        task_id="dbt_run_tests",
        bash_command="cd /opt/airflow/banking_dbt && dbt test --profiles-dir /opt/airflow/banking_dbt"
    )
    dbt_generate_docs = BashOperator(
        task_id="dbt_generate_docs",
        bash_command="cd /opt/airflow/banking_dbt && dbt docs generate --profiles-dir /opt/airflow/banking_dbt"
    )

    dbt_snapshot >> dbt_run_marts >> dbt_run_tests >> dbt_generate_docs