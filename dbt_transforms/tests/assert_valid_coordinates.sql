-- Test asserts that all latitude & longitude coordinates fall within geographical bounds
SELECT
    telemetry_fact_key,
    latitude,
    longitude
FROM {{ ref('fact_flight_telemetry') }}
WHERE latitude < -90.0 OR latitude > 90.0
   OR longitude < -180.0 OR longitude > 180.0
