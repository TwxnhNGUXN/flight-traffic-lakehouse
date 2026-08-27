{{ config(materialized='table') }}

WITH cleaned_flights AS (
    SELECT * FROM {{ ref('int_flights_cleaned') }}
),

classified AS (
    SELECT
        *,
        -- Extract Airline code (e.g., HVN, VJC, SIA, UAE)
        CASE
            WHEN callsign ~ '^[A-Z]{3}' THEN SUBSTRING(callsign FROM 1 FOR 3)
            WHEN callsign ~ '^[A-Z]{2}' THEN SUBSTRING(callsign FROM 1 FOR 2)
            ELSE 'OTHER'
        END AS airline_code,

        -- Classify Airline Name
        CASE
            WHEN callsign LIKE 'HVN%' THEN 'Vietnam Airlines'
            WHEN callsign LIKE 'VJC%' THEN 'VietJet Air'
            WHEN callsign LIKE 'BAV%' THEN 'Bamboo Airways'
            WHEN callsign LIKE 'SIA%' THEN 'Singapore Airlines'
            WHEN callsign LIKE 'THA%' THEN 'Thai Airways'
            WHEN callsign LIKE 'MAS%' THEN 'Malaysia Airlines'
            WHEN callsign LIKE 'CPA%' THEN 'Cathay Pacific'
            WHEN callsign LIKE 'UAE%' THEN 'Emirates'
            WHEN callsign LIKE 'QTR%' THEN 'Qatar Airways'
            WHEN callsign LIKE 'ANA%' THEN 'All Nippon Airways'
            WHEN callsign LIKE 'JAL%' THEN 'Japan Airlines'
            WHEN callsign LIKE 'KAL%' THEN 'Korean Air'
            WHEN callsign LIKE 'AAL%' THEN 'American Airlines'
            WHEN callsign LIKE 'DAL%' THEN 'Delta Air Lines'
            WHEN callsign LIKE 'UAL%' THEN 'United Airlines'
            WHEN callsign LIKE 'DLH%' THEN 'Lufthansa'
            WHEN callsign LIKE 'AFR%' THEN 'Air France'
            WHEN callsign LIKE 'BAW%' THEN 'British Airways'
            ELSE 'Other / Private Carrier'
        END AS airline_name,

        -- Classify Flight Phase (Climbing, Cruising, Descending, On Ground)
        CASE
            WHEN on_ground = TRUE OR altitude_meters < 50.0 THEN 'ON_GROUND'
            WHEN vertical_rate_mps > 2.5 THEN 'CLIMBING'
            WHEN vertical_rate_mps < -2.5 THEN 'DESCENDING'
            ELSE 'CRUISING'
        END AS flight_phase,

        -- Categorize Altitude Band
        CASE
            WHEN on_ground = TRUE OR altitude_feet < 1000 THEN 'Ground / Low (< 1k ft)'
            WHEN altitude_feet BETWEEN 1000 AND 10000 THEN 'Initial Climb / Approach (1k-10k ft)'
            WHEN altitude_feet BETWEEN 10000 AND 25000 THEN 'Mid Altitude (10k-25k ft)'
            ELSE 'High Cruise (> 25k ft)'
        END AS altitude_band
    FROM cleaned_flights
)

SELECT * FROM classified
