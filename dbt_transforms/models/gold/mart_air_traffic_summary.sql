{{ config(materialized='table') }}

WITH facts AS (
    SELECT * FROM {{ ref('fact_flight_telemetry') }}
),

countries AS (
    SELECT * FROM {{ ref('dim_countries') }}
)

SELECT
    f.date_key,
    c.world_region,
    c.country_name,
    f.flight_phase,
    COUNT(DISTINCT f.icao24) AS total_tracked_aircraft,
    COUNT(*) AS total_telemetry_pings,
    ROUND(AVG(f.altitude_feet)::NUMERIC, 2) AS avg_altitude_feet,
    ROUND(MAX(f.altitude_feet)::NUMERIC, 2) AS max_altitude_feet,
    ROUND(AVG(f.ground_speed_kmh)::NUMERIC, 2) AS avg_speed_kmh,
    ROUND(MAX(f.ground_speed_kmh)::NUMERIC, 2) AS max_speed_kmh
FROM facts f
LEFT JOIN countries c ON f.country_key = c.country_key
GROUP BY 1, 2, 3, 4
