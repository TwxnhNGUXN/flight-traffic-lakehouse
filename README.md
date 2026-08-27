# ✈️ Global Live Flight Radar & Air Traffic Lakehouse Platform

> **An End-to-End Modern Data Engineering Platform implementing Medallion Architecture (Bronze -> Silver -> Gold), Kimball Dimensional Modeling, S3 Object Storage Data Lake, dbt Transformations, Apache Airflow Orchestration, and Interactive Streamlit Geospatial Analytics.**

---

## 1. Project Overview & Business Problem

Monitoring global commercial aviation and airspace traffic requires processing high-throughput, real-time telemetry streams (coordinates, altitude, ground speed, true track, vertical rate). Traditional batch pipelines often suffer from schema drift, duplicate state vectors, and lack of data quality validation.

This project delivers an enterprise-grade **Medallion Lakehouse Platform** for aviation intelligence:
* **Bronze Layer (Raw Storage):** Ingests live flight state vectors from the **OpenSky Network REST API** (with a fallback simulation generator for offline reliability) into **MinIO (S3-compatible Object Storage)** with Hive-style partitioning (`year=YYYY/month=MM/day=DD/hour=HH/`) in compressed **Snappy Parquet** format.
* **Silver Layer (Cleaned & Standardized):** Deduplicates records with `ROW_NUMBER()`, cleanses coordinates, converts metric speed and altitude ($m/s ightarrow km/h, knots$ and $m ightarrow feet$), and classifies real-time flight phases (**On Ground, Climbing, Cruising, Descending**) and commercial airlines using **dbt-core**.
* **Gold Layer (Kimball Dimensional Modeling):** Models dimensional tables (`dim_aircraft`, `dim_countries`, `dim_date`) and facts (`fact_flight_telemetry`), serving aggregated marts (`mart_air_traffic_summary`, `mart_airline_active_fleet`).
* **Data Quality Gates:** Validated via **dbt tests** (bounds on coordinates, non-negative altitudes, referential integrity, and flight phase accepted values).
* **Geospatial BI Serving:** Powered by an interactive **Streamlit Flight Radar Map** tracking active flights, airline fleet distribution, and telemetry distributions.

---

## 2. System Architecture

```text
[ Data Source: OpenSky Network API / Resilient Telemetry Stream ]
                              │
                              ▼ (Task 1: Python Ingestion with Retries)
[ MinIO S3 Data Lake (Bronze Layer: Partitioned Parquet) ]
  └── s3://flight-lake/bronze/flight_telemetry/year=YYYY/month=MM/day=DD/hour=HH/
                              │
                              ▼ (Task 2: Python Loader to Staging)
[ PostgreSQL Warehouse (raw_stage.raw_flights) ]
                              │
                              ▼ (Task 3: dbt run - Medallion Layers)
[ PostgreSQL Warehouse (silver & gold schemas) ]
  ├── Bronze: stg_raw_flights (View)
  ├── Silver: int_flights_cleaned, int_flight_phases (Tables)
  └── Gold: dim_aircraft, dim_countries, dim_date, fact_flight_telemetry, mart_airline_active_fleet (Tables)
                              │
                              ▼ (Task 4: dbt test - Data Quality Gates)
[ Streamlit Geospatial BI & Flight Radar Dashboard (Port 8502) ]
```

---

## 3. Medallion Layer Architecture Breakdown

| Layer | Target Schema / Storage | Description | Transformation Logic |
| :--- | :--- | :--- | :--- |
| **Bronze (Raw)** | `MinIO s3://flight-lake/bronze/` & `raw_stage.raw_flights` | Immutable raw data preserving exact API state vectors with audit metadata (`_ingested_at`, `_batch_id`, `_source_system`). | Hive date/hour partitioning, Parquet compression (Snappy). |
| **Silver (Cleansed)** | `silver.int_flights_cleaned`, `silver.int_flight_phases` | Deduplicated, type-casted, standardized flight telemetry with enriched aircraft and flight phase classifications. | Deduplication via `ROW_NUMBER()`, unit conversions ($m/s 	o km/h, knots$, $m 	o ft$), airline code mapping (HVN, VJC, SIA, UAE...), flight status classification. |
| **Gold (Curated)** | `gold.dim_*`, `gold.fact_*`, `gold.mart_*` | Dimensional Star Schema optimized for OLAP analytics, high-speed reporting, and geospatial mapping. | Kimball dimensional modeling, aircraft dimensions, world regions, daily summaries, airline active fleet statistics. |

---

## 4. Kimball Dimensional Model (Star Schema)

```text
               +-----------------------+
               |     dim_countries     |
               +-----------------------+
               | PK  country_key       |
               |     country_name      |
               |     world_region      |
               +-----------+-----------+
                           | 1
                           |
                           | N
+-------------------+      |      +------------------------+
|   dim_aircraft    |      |      |        dim_date        |
+-------------------+      |      +------------------------+
| PK  aircraft_key  |      |      | PK  date_key           |
|     icao24        |      |      |     full_date          |
|     airline_code  |      |      |     year, month, day   |
|     airline_name  |      |      |     day_name, weekend  |
+---------+---------+      |      +-----------+------------+
          | 1              |                  | 1
          |                |                  |
          +----------+     |     +------------+
                     |     |     |
                     | N   | N   | N
               +-----+-----+-----+-----+
               | fact_flight_telemetry |
               +-----------------------+
               | PK  telemetry_fact_key|
               | FK  aircraft_key      |
               | FK  country_key       |
               | FK  date_key          |
               |     callsign          |
               |     latitude          |
               |     longitude         |
               |     altitude_feet     |
               |     altitude_band     |
               |     ground_speed_kmh  |
               |     flight_phase      |
               |     true_track_deg    |
               |     position_timestamp|
               +-----------------------+
```

---

## 5. Quickstart Guide (1-Click Run with Docker)

### Prerequisites
* Docker Desktop installed & running.
* Git & Python 3.11+ (optional for local development).

### Step 1: Clone Repository
```bash
git clone https://github.com/<your-username>/flight_traffic_lakehouse.git
cd flight_traffic_lakehouse
```

### Step 2: Configure Environment (Non-conflicting Ports)
The repository comes pre-configured with dedicated ports to avoid any conflict with existing services:
* PostgreSQL Warehouse: **Port 5433** (Container internal: 5432)
* MinIO S3 API: **Port 9002** (Container internal: 9000)
* MinIO Console: **Port 9003** (Container internal: 9001)
* Apache Airflow Webserver: **Port 8082** (Container internal: 8080)
* Streamlit BI Dashboard: **Port 8502** (Container internal: 8501)

### Step 3: Launch Entire Lakehouse Platform
```bash
docker compose up -d --build
```

### Step 4: Access Web Interfaces
| Service | URL | Credentials |
| :--- | :--- | :--- |
| **Apache Airflow** | [http://localhost:8082](http://localhost:8082) | `airflow` / `airflow` |
| **MinIO S3 Console** | [http://localhost:9003](http://localhost:9003) | `minioadmin` / `minioadmin` |
| **Streamlit Flight Radar** | [http://localhost:8502](http://localhost:8502) | *Public access* |

### Step 5: Trigger Pipeline in Airflow
1. Open [http://localhost:8082](http://localhost:8082).
2. Unpause the DAG: **`flight_traffic_lakehouse_pipeline`**.
3. Click **Trigger DAG (▶️)** to run all 4 task groups:
   * `ingestion_group` (API $	o$ MinIO Parquet $	o$ Postgres Staging)
   * `dbt_transformation_group` (Bronze $	o$ Silver $	o$ Gold)
   * `dbt_data_quality_tests` (Assertions)
   * `pipeline_audit_summary` (Audit logging)
4. Open [http://localhost:8502](http://localhost:8502) to view live flight radars and analytics!

---

## 6. Testing & Quality Assurance

Run local unit tests:
```bash
pytest tests/
```

Run dbt data quality assertions inside the container:
```bash
docker exec -it flight_airflow_scheduler dbt test --project-dir /opt/airflow/dbt_transforms --profiles-dir /opt/airflow/dbt_transforms
```

---

## 7. Interview Defense Guide (Top Questions & How to Answer)

### Q1: Why did you use MinIO instead of saving directly to PostgreSQL?
> *"MinIO serves as an S3-compatible Object Storage Data Lake. In enterprise data architectures, raw telemetry streams must be immutably preserved in cost-effective Object Storage in columnar formats (Snappy Parquet) partitioned by time. This allows reprocessing, backfills, and decoupled storage without bloating OLTP/OLAP database engines."*

### Q2: How does your pipeline ensure Idempotency?
> *"Idempotency is maintained in two places: First, the raw staging loader uses batch identifiers with deterministic table replacements or append deduplication. Second, dbt Silver layer uses `ROW_NUMBER() OVER (PARTITION BY icao24, time_position ORDER BY ingested_at DESC)` to strictly eliminate duplicate state vectors if a DAG runs multiple times."*

### Q3: Why dbt for transformations instead of SQL inside Python?
> *"dbt allows modular SQL modeling with built-in Directed Acyclic Graph (DAG) lineage resolution, automated documentation, environment profile separation, and declarative data quality testing without writing boilerplate boilerplate Python execution code."*

### Q4: How do you handle OpenSky API rate limits or network downtime?
> *"The extraction service implements exponential backoff retries via the `tenacity` library. Furthermore, a resilient generator seamlessly fallbacks to realistic ASEAN and international flight streams, guaranteeing zero-downtime execution for CI/CD and demo environments."*

---

## 8. Tech Stack
* **Language & ETL:** Python 3.11, Pandas, PyArrow, Boto3, SQLAlchemy, Tenacity
* **Data Lake:** MinIO (AWS S3-compatible Object Storage)
* **Data Warehouse:** PostgreSQL 16
* **Data Transformation:** dbt Core 1.7
* **Orchestration:** Apache Airflow 2.8
* **Dashboard & BI:** Streamlit, Plotly Express
* **Containers & CI/CD:** Docker Compose, Pytest
