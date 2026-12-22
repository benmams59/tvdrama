FROM apache/airflow:2.11.2-python3.11
RUN pip install --no-cache-dir pyarrow google-cloud-storage google-cloud-bigquery
# dbt dans un environnement séparé pour éviter les conflits avec Airflow
USER root
RUN python -m venv /opt/dbt-venv && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-bigquery>=1.8,<2.0"
USER airflow
