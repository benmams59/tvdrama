"""DAG : IMDb -> Parquet -> GCS -> BigQuery -> dbt build."""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

DBT = "/opt/dbt-venv/bin/dbt"

with DAG(
    dag_id="tvdrama_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule="@weekly",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=2)},
    tags=["imdb", "tvdrama"],
) as dag:
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            f"cd /opt/project/dbt && {DBT} build --profiles-dir . --target prod "
            "--target-path /tmp/dbt_target --log-path /tmp/dbt_logs"
        ),
    )

    for table in ("title_basics", "title_episode", "title_ratings"):
        steps = [
            BashOperator(
                task_id=f"{step}_{table}",
                bash_command=f"python /opt/project/orchestration/scripts/ingest.py {step} {table}",
            )
            for step in ("extract", "upload", "load")
        ]
        steps[0] >> steps[1] >> steps[2] >> dbt_build
