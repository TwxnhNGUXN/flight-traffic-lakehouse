{{ config(materialized='view') }}

WITH raw_source AS (
    SELECT
        TRIM(icao24) AS icao24,
        TRIM(callsign) AS callsign,
        TRIM(origin_country) AS origin_country,
        time_position,
        last_contact,
        longitude::NUMERIC(9, 4) AS longitude,
        latitude::NUMERIC(9, 4) AS latitude,
        baro_altitude::NUMERIC(10, 2) AS baro_altitude_meters,
        on_ground::BOOLEAN AS on_ground,
        velocity::NUMERIC(10, 2) AS velocity_mps,
        true_track::NUMERIC(6, 2) AS true_track_degrees,
        vertical_rate::NUMERIC(6, 2) AS vertical_rate_mps,
        geo_altitude::NUMERIC(10, 2) AS geo_altitude_meters,
        squawk,
        _ingested_at::TIMESTAMP AS ingested_at,
        _batch_id AS batch_id,
        _source_system AS source_system
    FROM {{ source('raw_stage', 'raw_flights') }}
    WHERE icao24 IS NOT NULL
)

SELECT * FROM raw_source
