{{ config(materialized='table') }}

WITH aircraft_source AS (
    SELECT DISTINCT
        icao24,
        airline_code,
        airline_name,
        origin_country
    FROM {{ ref('int_flight_phases') }}
)

SELECT
    ROW_NUMBER() OVER (ORDER BY icao24) AS aircraft_key,
    icao24,
    airline_code,
    airline_name,
    origin_country,
    CURRENT_TIMESTAMP AS dwh_updated_at
FROM aircraft_source
