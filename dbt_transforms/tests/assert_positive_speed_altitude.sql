-- Test asserts that altitude and ground speeds are non-negative
SELECT
    telemetry_fact_key,
    altitude_feet,
    ground_speed_kmh
FROM {{ ref('fact_flight_telemetry') }}
WHERE altitude_feet < 0.0 OR ground_speed_kmh < 0.0
