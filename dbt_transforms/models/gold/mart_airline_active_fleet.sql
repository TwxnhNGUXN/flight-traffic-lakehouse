{{ config(materialized='table') }}

WITH facts AS (
    SELECT * FROM {{ ref('fact_flight_telemetry') }}
),

aircraft AS (
    SELECT * FROM {{ ref('dim_aircraft') }}
)

SELECT
    a.airline_code,
    a.airline_name,
    COUNT(DISTINCT f.icao24) AS active_fleet_size,
    COUNT(CASE WHEN f.flight_phase = 'CRUISING' THEN 1 END) AS cruising_flights_count,
    COUNT(CASE WHEN f.flight_phase = 'CLIMBING' THEN 1 END) AS climbing_flights_count,
    COUNT(CASE WHEN f.flight_phase = 'DESCENDING' THEN 1 END) AS descending_flights_count,
    COUNT(CASE WHEN f.flight_phase = 'ON_GROUND' THEN 1 END) AS on_ground_count,
    ROUND(AVG(CASE WHEN f.flight_phase = 'CRUISING' THEN f.altitude_feet END)::NUMERIC, 2) AS avg_cruise_altitude_feet,
    ROUND(AVG(CASE WHEN f.flight_phase = 'CRUISING' THEN f.ground_speed_kmh END)::NUMERIC, 2) AS avg_cruise_speed_kmh
FROM facts f
JOIN aircraft a ON f.aircraft_key = a.aircraft_key
GROUP BY 1, 2
ORDER BY active_fleet_size DESC
