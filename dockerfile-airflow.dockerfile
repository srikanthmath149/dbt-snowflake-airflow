
ARG AIRFLOW_VERSION=3.4.0
FROM apache/airflow:${AIRFLOW_VERSION}

ARG AIRFLOW_VERSION
USER airflow

RUN pip install --no-cache-dir \
    "apache-airflow==${AIRFLOW_VERSION}" \
    dbt-snowflake \
    apache-airflow-providers-postgres \
    apache-airflow-providers-amazon \
    kafka-python

WORKDIR /opt/airflow

USER airflow
