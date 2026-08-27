from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

default_args = {
    "owner": "flight_data_engineering",
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

def run_bronze_flight_ingestion(**kwargs):
    from src.extractors.ingestion_service import BronzeFlightIngestionService
    service = BronzeFlightIngestionService()
    result = service.run_ingestion(target_count=350)
    return result

def run_bronze_to_postgres_load(**kwargs):
    from src.loaders.bronze_to_postgres_loader import BronzeToPostgresLoader
    loader = BronzeToPostgresLoader()
    summary = loader.load_latest_bronze_to_raw(if_exists="replace")
    return summary

def print_flight_audit_summary(**kwargs):
    ti = kwargs["ti"]
    ingest_res = ti.xcom_pull(task_ids="ingestion_group.ingest_flights_to_minio")
    load_res = ti.xcom_pull(task_ids="ingestion_group.load_minio_to_postgres")
    print("=" * 65)
    print("✈️ FLIGHT TRAFFIC LAKEHOUSE PIPELINE EXECUTED SUCCESSFULLY")
    print(f"📦 MinIO Bronze Ingest Result: {ingest_res}")
    print(f"💾 PostgreSQL Raw Load Result: {load_res}")
    print("=" * 65)

with DAG(
    dag_id="flight_traffic_lakehouse_pipeline",
    default_args=default_args,
    description="End-to-End Flight Telemetry Pipeline: OpenSky API -> MinIO S3 -> PostgreSQL -> dbt (Bronze/Silver/Gold) -> Data Quality",
    schedule_interval="@hourly",
    catchup=False,
    tags=["flight", "radar", "telemetry", "lakehouse", "dbt", "minio"],
) as dag:

    # 1. Ingestion Group
    with TaskGroup("ingestion_group", tooltip="Extract telemetry to MinIO Bronze and load into Postgres Staging") as ingestion_group:
        ingest_task = PythonOperator(
            task_id="ingest_flights_to_minio",
            python_callable=run_bronze_flight_ingestion,
            provide_context=True,
        )

        load_task = PythonOperator(
            task_id="load_minio_to_postgres",
            python_callable=run_bronze_to_postgres_load,
            provide_context=True,
        )

        ingest_task >> load_task

    # 2. dbt Transformation Group
    with TaskGroup("dbt_transformation_group", tooltip="Execute Medallion dbt models") as dbt_group:
        dbt_deps = BashOperator(
            task_id="dbt_deps",
            bash_command="dbt deps --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms || true",
        )

        dbt_bronze = BashOperator(
            task_id="dbt_run_bronze",
            bash_command="dbt run --select bronze --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms",
        )

        dbt_silver = BashOperator(
            task_id="dbt_run_silver",
            bash_command="dbt run --select silver --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms",
        )

        dbt_gold = BashOperator(
            task_id="dbt_run_gold",
            bash_command="dbt run --select gold --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms",
        )

        dbt_deps >> dbt_bronze >> dbt_silver >> dbt_gold

    # 3. Data Quality Gate
    dbt_test = BashOperator(
        task_id="dbt_data_quality_tests",
        bash_command="dbt test --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms",
    )

    # 4. Pipeline Summary
    summary_task = PythonOperator(
        task_id="pipeline_audit_summary",
        python_callable=print_flight_audit_summary,
        provide_context=True,
    )

    # Pipeline Dependencies
    ingestion_group >> dbt_group >> dbt_test >> summary_task
