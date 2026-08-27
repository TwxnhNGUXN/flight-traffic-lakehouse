{{ config(materialized='table') }}

WITH telemetry AS (
    SELECT * FROM {{ ref('int_flight_phases') }}
),

dim_aircraft AS (
    SELECT aircraft_key, icao24 FROM {{ ref('dim_aircraft') }}
),

dim_countries AS (
    SELECT country_key, country_name FROM {{ ref('dim_countries') }}
)

SELECT
    ROW_NUMBER() OVER (ORDER BY t.position_timestamp, t.icao24) AS telemetry_fact_key,
    a.aircraft_key,
    c.country_key,
    TO_CHAR(t.position_timestamp, 'YYYYMMDD')::INT AS date_key,
    t.icao24,
    t.callsign,
    t.position_timestamp,
    t.latitude,
    t.longitude,
    t.altitude_meters,
    t.altitude_feet,
    t.altitude_band,
    t.on_ground,
    t.velocity_mps,
    t.ground_speed_kmh,
    t.ground_speed_knots,
    t.true_track_degrees,
    t.vertical_rate_mps,
    t.flight_phase,
    t.squawk,
    t.batch_id,
    t.ingested_at
FROM telemetry t
LEFT JOIN dim_aircraft a ON t.icao24 = a.icao24
LEFT JOIN dim_countries c ON t.origin_country = c.country_name
