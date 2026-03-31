-- ============================================================================
-- AVIATION INTELLIGENCE PLATFORM - MIGRATION: Initial Schema
-- ============================================================================

BEGIN;

-- Version tracking
CREATE TABLE IF NOT EXISTS schema_migrations (
    version VARCHAR(50) PRIMARY KEY,
    applied_at TIMESTAMPTZ DEFAULT NOW(),
    description TEXT
);

INSERT INTO schema_migrations (version, description) 
VALUES ('001', 'Initial core schema with all tables, indexes, and seed data');

-- Run the core schema
\i ../schemas/001_core_tables.sql

-- Create materialized views for dashboard performance

-- Airline Summary View
CREATE MATERIALIZED VIEW mv_airline_summary AS
SELECT 
    a.id AS airline_id,
    a.name AS airline_name,
    a.iata_code,
    c.name AS country,
    c.iso_alpha2 AS country_code,
    r.name AS region,
    reg.code AS regulator_code,
    a.segment,
    a.market_type,
    a.fleet_size,
    a.alliance,
    COUNT(DISTINCT rt.id) AS route_count,
    COALESCE(f.latest_revenue, 0) AS latest_revenue_usd,
    COALESCE(f.latest_net_income, 0) AS latest_net_income_usd,
    COALESCE(f.latest_load_factor, 0) AS latest_load_factor
FROM airlines a
LEFT JOIN countries c ON a.country_id = c.id
LEFT JOIN regions r ON a.region_id = r.id
LEFT JOIN regulators reg ON a.regulator_id = reg.id
LEFT JOIN routes rt ON rt.airline_id = a.id AND rt.is_active = TRUE
LEFT JOIN LATERAL (
    SELECT revenue_usd AS latest_revenue, 
           net_income_usd AS latest_net_income,
           load_factor AS latest_load_factor
    FROM financials WHERE airline_id = a.id 
    ORDER BY period_end DESC LIMIT 1
) f ON TRUE
GROUP BY a.id, a.name, a.iata_code, c.name, c.iso_alpha2, 
         r.name, reg.code, a.segment, a.market_type, a.fleet_size, a.alliance,
         f.latest_revenue, f.latest_net_income, f.latest_load_factor;

CREATE UNIQUE INDEX idx_mv_airline_summary_id ON mv_airline_summary(airline_id);

-- Flight Statistics View
CREATE MATERIALIZED VIEW mv_flight_stats_daily AS 
SELECT 
    DATE(scheduled_departure) AS flight_date,
    airline_id,
    origin_airport_id,
    destination_airport_id,
    segment,
    market_type,
    COUNT(*) AS total_flights,
    COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled_flights,
    AVG(delay_minutes) FILTER (WHERE delay_minutes > 0) AS avg_delay_minutes,
    MAX(delay_minutes) AS max_delay_minutes
FROM flights
WHERE scheduled_departure >= NOW() - INTERVAL '90 days'
GROUP BY DATE(scheduled_departure), airline_id, origin_airport_id, 
         destination_airport_id, segment, market_type;

-- Regulator Activity View
CREATE MATERIALIZED VIEW mv_regulator_activity AS
SELECT 
    reg.id AS regulator_id,
    reg.code AS regulator_code,
    reg.name AS regulator_name,
    c.name AS country,
    r.name AS region,
    COUNT(p.id) AS total_policies,
    COUNT(p.id) FILTER (WHERE p.published_date >= NOW() - INTERVAL '30 days') AS policies_last_30d,
    COUNT(p.id) FILTER (WHERE p.published_date >= NOW() - INTERVAL '7 days') AS policies_last_7d,
    AVG(p.impact_score) AS avg_impact_score
FROM regulators reg
LEFT JOIN countries c ON reg.country_id = c.id
LEFT JOIN regions r ON reg.region_id = r.id
LEFT JOIN policies p ON p.regulator_id = reg.id
GROUP BY reg.id, reg.code, reg.name, c.name, r.name;

COMMIT;
