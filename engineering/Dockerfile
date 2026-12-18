FROM apache/airflow:2.10.5-python3.12

USER root
RUN python -m venv /opt/dbt-venv && chown -R airflow:root /opt/dbt-venv
USER airflow
COPY --chown=airflow:root engineering/requirements.txt /opt/dataflow/requirements.txt
RUN pip install --no-cache-dir "apache-airflow==2.10.5" -r /opt/dataflow/requirements.txt \
    && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-core==1.9.4" "dbt-clickhouse==1.9.2"
COPY --chown=airflow:root engineering/dataflow_etl /opt/dataflow/engineering/dataflow_etl
COPY --chown=airflow:root engineering/airflow /opt/airflow/dags
COPY --chown=airflow:root engineering/dbt /opt/dataflow/dbt
ENV PYTHONPATH=/opt/dataflow/engineering
