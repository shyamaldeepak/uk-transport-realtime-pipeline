# If this tag fails to pull, check https://hub.docker.com/r/apache/airflow/tags
# for a current 2.x release and update the tag below.
FROM apache/airflow:2.9.3-python3.11

COPY ingestion/requirements.txt /tmp/ingestion-requirements.txt
RUN pip install --no-cache-dir -r /tmp/ingestion-requirements.txt

COPY dbt/requirements.txt /tmp/dbt-requirements.txt
RUN pip install --no-cache-dir -r /tmp/dbt-requirements.txt

COPY ingestion /opt/airflow/ingestion
ENV PYTHONPATH="/opt/airflow/ingestion:${PYTHONPATH}"
