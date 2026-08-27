{{ config(materialized='table') }}

WITH source_data AS (
    SELECT * FROM {{ ref('stg_raw_flights') }}
),

deduped AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY icao24, time_position 
            ORDER BY ingested_at DESC
        ) AS row_num
    FROM source_data
    WHERE 
        latitude BETWEEN -90.0 AND 90.0
        AND longitude BETWEEN -180.0 AND 180.0
        AND (baro_altitude_meters >= 0.0 OR baro_altitude_meters IS NULL)
),

unit_converted AS (
    SELECT
        icao24,
        COALESCE(NULLIF(callsign, ''), 'UNKNOWN') AS callsign,
        COALESCE(NULLIF(origin_country, ''), 'Unknown Country') AS origin_country,
        TO_TIMESTAMP(time_position) AS position_timestamp,
        TO_TIMESTAMP(last_contact) AS last_contact_timestamp,
        longitude,
        latitude,
        COALESCE(baro_altitude_meters, 0.0) AS altitude_meters,
        ROUND((COALESCE(baro_altitude_meters, 0.0) * 3.28084)::NUMERIC, 2) AS altitude_feet,
        on_ground,
        COALESCE(velocity_mps, 0.0) AS velocity_mps,
        ROUND((COALESCE(velocity_mps, 0.0) * 3.6)::NUMERIC, 2) AS ground_speed_kmh,
        ROUND((COALESCE(velocity_mps, 0.0) * 1.94384)::NUMERIC, 2) AS ground_speed_knots,
        true_track_degrees,
        COALESCE(vertical_rate_mps, 0.0) AS vertical_rate_mps,
        squawk,
        ingested_at,
        batch_id
    FROM deduped
    WHERE row_num = 1
)

SELECT * FROM unit_converted
