"""Airflow owns task scheduling, retries and the dbt build."""

import asyncio
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from dataflow_etl.runtime import finish, run


def ingest_task(**context):
    conf = context["dag_run"].conf
    try:
        return run(conf["workspace_id"], conf["run_id"])
    except Exception as exc:
        # External exceptions may contain connection details.
        raise RuntimeError(f"Ingestion failed: {type(exc).__name__}") from None


def complete_task(**context):
    conf = context["dag_run"].conf
    asyncio.run(finish(conf["workspace_id"], conf["run_id"], "succeeded"))


def failed_task(context):
    conf = context["dag_run"].conf
    asyncio.run(finish(conf["workspace_id"], conf["run_id"], "failed"))


with DAG(
    dag_id="dataflow_ecommerce",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(seconds=30),
        "on_failure_callback": failed_task,
    },
    tags=["dataflow"],
) as dag:
    ingest = PythonOperator(task_id="ingest", python_callable=ingest_task)
    build = BashOperator(
        task_id="dbt_build",
        bash_command="/opt/dbt-venv/bin/dbt build --project-dir /opt/dataflow/dbt "
        "--profiles-dir /opt/dataflow/dbt",
    )
    complete = PythonOperator(task_id="complete", python_callable=complete_task)
    ingest >> build >> complete
