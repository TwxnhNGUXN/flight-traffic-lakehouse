{{ config(materialized='table') }}

WITH countries_source AS (
    SELECT DISTINCT origin_country AS country_name
    FROM {{ ref('int_flight_phases') }}
)

SELECT
    ROW_NUMBER() OVER (ORDER BY country_name) AS country_key,
    country_name,
    CASE
        WHEN country_name IN ('Vietnam', 'Singapore', 'Thailand', 'Malaysia', 'Indonesia', 'Philippines', 'Cambodia', 'Laos', 'Myanmar') THEN 'ASEAN'
        WHEN country_name IN ('Japan', 'South Korea', 'China', 'Taiwan', 'Hong Kong') THEN 'East Asia'
        WHEN country_name IN ('United Arab Emirates', 'Qatar', 'Saudi Arabia') THEN 'Middle East'
        WHEN country_name IN ('United Kingdom', 'Germany', 'France', 'Netherlands', 'Italy', 'Spain', 'Switzerland') THEN 'Europe'
        WHEN country_name IN ('United States', 'Canada', 'Mexico', 'Brazil') THEN 'Americas'
        WHEN country_name IN ('Australia', 'New Zealand') THEN 'Oceania'
        ELSE 'Other Global'
    END AS world_region,
    CURRENT_TIMESTAMP AS dwh_updated_at
FROM countries_source
