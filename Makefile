-include .env
export

.PHONY: install test sample dbt-local demo infra up run down dashboard docs destroy

install:
	pip install -r requirements-dev.txt

test:
	pytest -q

sample:
	python config/make_sample.py

dbt-local:
	cd dbt && dbt build --profiles-dir . --target dev

demo: sample dbt-local
	DATA_SOURCE=duckdb streamlit run dashboard/app.py

infra:
	cd terraform && terraform init && terraform apply -var="project_id=$(GCP_PROJECT_ID)" -var="location=$(BQ_LOCATION)"

up:
	docker compose up -d --build

run:
	docker compose exec airflow airflow dags unpause tvdrama_pipeline
	docker compose exec airflow airflow dags trigger tvdrama_pipeline

dashboard:
	DATA_SOURCE=bigquery GOOGLE_APPLICATION_CREDENTIALS=$(CURDIR)/keys/sa.json streamlit run dashboard/app.py

docs:
	docker compose exec airflow bash -c "cd /opt/project/dbt && /opt/dbt-venv/bin/dbt docs generate --profiles-dir . --target prod --target-path /tmp/dbt_docs --log-path /tmp/dbt_logs"
	docker compose cp airflow:/tmp/dbt_docs ./docs/dbt

down:
	docker compose down

destroy:
	cd terraform && terraform destroy -var="project_id=$(GCP_PROJECT_ID)" -var="location=$(BQ_LOCATION)"
