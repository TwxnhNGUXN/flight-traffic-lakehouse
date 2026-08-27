.PHONY: up down logs test ps clean dbt-run dbt-test

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

ps:
	docker compose ps

test:
	pytest tests/

dbt-run:
	docker exec -it flight_airflow_scheduler dbt run --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms

dbt-test:
	docker exec -it flight_airflow_scheduler dbt test --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms

clean:
	docker compose down -v
