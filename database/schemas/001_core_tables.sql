-- ============================================================================
-- AVIATION INTELLIGENCE PLATFORM - CORE DATABASE SCHEMA
-- Medallion Architecture: Gold Layer (Business-Ready)
-- ============================================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ============================================================================
-- ENUMS
-- ============================================================================

CREATE TYPE segment_type AS ENUM ('passenger', 'cargo', 'mro', 'general_aviation', 'military');
CREATE TYPE market_type AS ENUM ('primary', 'secondary', 'emerging');
CREATE TYPE data_category AS ENUM ('safety', 'finance', 'operations', 'policy', 'traffic', 'maintenance');
CREATE TYPE source_tier AS ENUM ('bronze', 'silver', 'gold');
CREATE TYPE alert_severity AS ENUM ('low', 'medium', 'high', 'critical');

-- ============================================================================
-- 1. REGIONS & COUNTRIES
-- ============================================================================

CREATE TABLE regions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    code VARCHAR(10) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE countries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    iso_alpha2 CHAR(2) NOT NULL UNIQUE,
    iso_alpha3 CHAR(3) NOT NULL UNIQUE,
    region_id UUID REFERENCES regions(id),
    geom GEOMETRY(Point, 4326),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_countries_region ON countries(region_id);

-- ============================================================================
-- 2. REGULATORS
-- ============================================================================

CREATE TABLE regulators (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,  -- FAA, DGCA, EASA, etc.
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    website_url TEXT,
    scrape_config JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_regulators_country ON regulators(country_id);
CREATE INDEX idx_regulators_code ON regulators(code);

-- ============================================================================
-- 3. AIRPORTS
-- ============================================================================

CREATE TABLE airports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    iata_code CHAR(3) UNIQUE,
    icao_code CHAR(4) UNIQUE,
    name VARCHAR(300) NOT NULL,
    city VARCHAR(200),
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    geom GEOMETRY(Point, 4326),
    elevation_ft INTEGER,
    timezone VARCHAR(50),
    airport_type VARCHAR(50), -- international, domestic, military
    runway_count INTEGER,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_airports_country ON airports(country_id);
CREATE INDEX idx_airports_geom ON airports USING GIST(geom);
CREATE INDEX idx_airports_iata ON airports(iata_code);

-- ============================================================================
-- 4. AIRLINES
-- ============================================================================

CREATE TABLE airlines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(300) NOT NULL,
    iata_code CHAR(2),
    icao_code CHAR(3),
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    segment segment_type DEFAULT 'passenger',
    market_type market_type DEFAULT 'primary',
    alliance VARCHAR(50),  -- Star Alliance, OneWorld, SkyTeam
    fleet_size INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    founded_year INTEGER,
    hub_airports UUID[] DEFAULT '{}',
    stock_ticker VARCHAR(20),
    website_url TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_airlines_country ON airlines(country_id);
CREATE INDEX idx_airlines_segment ON airlines(segment);
CREATE INDEX idx_airlines_market ON airlines(market_type);
CREATE INDEX idx_airlines_iata ON airlines(iata_code);

-- ============================================================================
-- 5. FLIGHTS
-- ============================================================================

CREATE TABLE flights (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    flight_number VARCHAR(20) NOT NULL,
    airline_id UUID REFERENCES airlines(id),
    origin_airport_id UUID REFERENCES airports(id),
    destination_airport_id UUID REFERENCES airports(id),
    scheduled_departure TIMESTAMPTZ,
    actual_departure TIMESTAMPTZ,
    scheduled_arrival TIMESTAMPTZ,
    actual_arrival TIMESTAMPTZ,
    status VARCHAR(30),  -- scheduled, departed, en_route, landed, cancelled, diverted
    aircraft_type VARCHAR(50),
    aircraft_registration VARCHAR(20),
    segment segment_type DEFAULT 'passenger',
    delay_minutes INTEGER DEFAULT 0,
    cancellation_reason TEXT,
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    market_type market_type DEFAULT 'primary',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_flights_airline ON flights(airline_id);
CREATE INDEX idx_flights_origin ON flights(origin_airport_id);
CREATE INDEX idx_flights_dest ON flights(destination_airport_id);
CREATE INDEX idx_flights_departure ON flights(scheduled_departure);
CREATE INDEX idx_flights_status ON flights(status);
CREATE INDEX idx_flights_segment ON flights(segment);

-- Partitioning for high-volume flight data
-- CREATE TABLE flights PARTITION BY RANGE (scheduled_departure);

-- ============================================================================
-- 6. ROUTES
-- ============================================================================

CREATE TABLE routes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    airline_id UUID REFERENCES airlines(id),
    origin_airport_id UUID REFERENCES airports(id),
    destination_airport_id UUID REFERENCES airports(id),
    segment segment_type DEFAULT 'passenger',
    market_type market_type DEFAULT 'primary',
    frequency_weekly INTEGER,
    avg_load_factor DECIMAL(5,2),
    avg_fare_usd DECIMAL(10,2),
    distance_km INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_routes_airline ON routes(airline_id);
CREATE INDEX idx_routes_origin_dest ON routes(origin_airport_id, destination_airport_id);

-- ============================================================================
-- 7. POLICIES & REGULATORY DOCUMENTS
-- ============================================================================

CREATE TABLE policies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    regulator_id UUID REFERENCES regulators(id),
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    document_type VARCHAR(50),  -- circular, advisory, regulation, amendment, notice
    reference_number VARCHAR(100),
    published_date DATE,
    effective_date DATE,
    expiry_date DATE,
    category data_category DEFAULT 'policy',
    segment segment_type,
    market_type market_type,
    summary TEXT,
    full_text TEXT,
    source_url TEXT,
    tags TEXT[] DEFAULT '{}',
    entities JSONB DEFAULT '{}',  -- extracted entities
    sentiment_score DECIMAL(4,3),
    impact_score DECIMAL(4,3),
    is_active BOOLEAN DEFAULT TRUE,
    raw_html TEXT,
    data_tier source_tier DEFAULT 'gold',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_policies_regulator ON policies(regulator_id);
CREATE INDEX idx_policies_country ON policies(country_id);
CREATE INDEX idx_policies_category ON policies(category);
CREATE INDEX idx_policies_published ON policies(published_date);
CREATE INDEX idx_policies_tags ON policies USING GIN(tags);
CREATE INDEX idx_policies_fulltext ON policies USING GIN(to_tsvector('english', title || ' ' || COALESCE(summary, '')));

-- ============================================================================
-- 8. FINANCIALS
-- ============================================================================

CREATE TABLE financials (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    airline_id UUID REFERENCES airlines(id),
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    segment segment_type DEFAULT 'passenger',
    market_type market_type DEFAULT 'primary',
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    period_type VARCHAR(20),  -- quarterly, annual, monthly
    revenue_usd DECIMAL(15,2),
    operating_income_usd DECIMAL(15,2),
    net_income_usd DECIMAL(15,2),
    ebitda_usd DECIMAL(15,2),
    total_assets_usd DECIMAL(15,2),
    total_debt_usd DECIMAL(15,2),
    cash_usd DECIMAL(15,2),
    passenger_count BIGINT,
    cargo_tons DECIMAL(12,2),
    load_factor DECIMAL(5,2),
    yield_per_rpm DECIMAL(8,4),
    casm DECIMAL(8,4),  -- cost per available seat mile
    rasm DECIMAL(8,4),  -- revenue per available seat mile
    stock_price DECIMAL(10,2),
    market_cap_usd DECIMAL(15,2),
    pe_ratio DECIMAL(8,2),
    source VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_financials_airline ON financials(airline_id);
CREATE INDEX idx_financials_period ON financials(period_start, period_end);
CREATE INDEX idx_financials_segment ON financials(segment);

-- ============================================================================
-- 9. NEWS & INTELLIGENCE
-- ============================================================================

CREATE TABLE news (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    source VARCHAR(200),
    source_url TEXT,
    published_at TIMESTAMPTZ,
    author VARCHAR(200),
    summary TEXT,
    full_text TEXT,
    category data_category,
    segment segment_type,
    market_type market_type,
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    airline_ids UUID[] DEFAULT '{}',
    tags TEXT[] DEFAULT '{}',
    entities JSONB DEFAULT '{}',
    sentiment_score DECIMAL(4,3),
    relevance_score DECIMAL(4,3),
    is_breaking BOOLEAN DEFAULT FALSE,
    data_tier source_tier DEFAULT 'gold',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_news_published ON news(published_at);
CREATE INDEX idx_news_category ON news(category);
CREATE INDEX idx_news_country ON news(country_id);
CREATE INDEX idx_news_tags ON news USING GIN(tags);
CREATE INDEX idx_news_fulltext ON news USING GIN(to_tsvector('english', title || ' ' || COALESCE(summary, '')));

-- ============================================================================
-- 10. SUPPLIERS & OEMs
-- ============================================================================

CREATE TABLE suppliers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(300) NOT NULL,
    supplier_type VARCHAR(50),  -- OEM, MRO, parts, services, technology
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    segment segment_type,
    market_type market_type DEFAULT 'primary',
    stock_ticker VARCHAR(20),
    website_url TEXT,
    annual_revenue_usd DECIMAL(15,2),
    employee_count INTEGER,
    specializations TEXT[] DEFAULT '{}',
    certifications TEXT[] DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_suppliers_type ON suppliers(supplier_type);
CREATE INDEX idx_suppliers_country ON suppliers(country_id);

-- ============================================================================
-- 11. SPARE PARTS
-- ============================================================================

CREATE TABLE spare_parts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    part_number VARCHAR(100) NOT NULL,
    description TEXT,
    manufacturer VARCHAR(200),
    supplier_id UUID REFERENCES suppliers(id),
    aircraft_types TEXT[] DEFAULT '{}',
    category VARCHAR(100),  -- engine, avionics, airframe, landing_gear, interior
    condition VARCHAR(30),  -- new, overhauled, serviceable, as_removed
    price_usd DECIMAL(12,2),
    lead_time_days INTEGER,
    certification VARCHAR(50),  -- FAA, EASA, dual_release
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    segment segment_type DEFAULT 'mro',
    market_type market_type DEFAULT 'secondary',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_spare_parts_number ON spare_parts(part_number);
CREATE INDEX idx_spare_parts_supplier ON spare_parts(supplier_id);
CREATE INDEX idx_spare_parts_category ON spare_parts(category);

-- ============================================================================
-- 12. MRO EVENTS
-- ============================================================================

CREATE TABLE mro_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    airline_id UUID REFERENCES airlines(id),
    supplier_id UUID REFERENCES suppliers(id),
    aircraft_registration VARCHAR(20),
    aircraft_type VARCHAR(50),
    event_type VARCHAR(50),  -- c_check, d_check, engine_overhaul, component_repair, line_maintenance
    facility_location VARCHAR(200),
    start_date DATE,
    end_date DATE,
    estimated_cost_usd DECIMAL(12,2),
    actual_cost_usd DECIMAL(12,2),
    status VARCHAR(30),  -- scheduled, in_progress, completed, cancelled
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    regulator_id UUID REFERENCES regulators(id),
    segment segment_type DEFAULT 'mro',
    market_type market_type DEFAULT 'secondary',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_mro_events_airline ON mro_events(airline_id);
CREATE INDEX idx_mro_events_supplier ON mro_events(supplier_id);
CREATE INDEX idx_mro_events_type ON mro_events(event_type);
CREATE INDEX idx_mro_events_status ON mro_events(status);

-- ============================================================================
-- 13. SUPPLIER-AIRLINE RELATIONSHIPS (Graph-ready)
-- ============================================================================

CREATE TABLE supplier_airline_links (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    supplier_id UUID REFERENCES suppliers(id),
    airline_id UUID REFERENCES airlines(id),
    relationship_type VARCHAR(50),  -- parts_supplier, mro_provider, technology_partner, lessor
    contract_value_usd DECIMAL(15,2),
    start_date DATE,
    end_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_sal_supplier ON supplier_airline_links(supplier_id);
CREATE INDEX idx_sal_airline ON supplier_airline_links(airline_id);

-- ============================================================================
-- 14. DATA LINEAGE & INGESTION TRACKING
-- ============================================================================

CREATE TABLE data_sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    source_type VARCHAR(50),  -- api, scrape, file, stream
    url TEXT,
    config JSONB DEFAULT '{}',
    schedule VARCHAR(50),  -- cron expression
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE ingestion_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id UUID REFERENCES data_sources(id),
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    status VARCHAR(30),  -- running, success, failed, partial
    records_fetched INTEGER DEFAULT 0,
    records_processed INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    data_tier source_tier,
    error_message TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ingestion_source ON ingestion_logs(source_id);
CREATE INDEX idx_ingestion_status ON ingestion_logs(status);

-- ============================================================================
-- 15. ALERTS & NOTIFICATIONS
-- ============================================================================

CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    description TEXT,
    severity alert_severity DEFAULT 'medium',
    category data_category,
    source_type VARCHAR(50),  -- policy_change, financial_risk, route_disruption, anomaly
    source_id UUID,  -- reference to source record
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    airline_id UUID REFERENCES airlines(id),
    regulator_id UUID REFERENCES regulators(id),
    is_read BOOLEAN DEFAULT FALSE,
    is_dismissed BOOLEAN DEFAULT FALSE,
    triggered_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_alerts_severity ON alerts(severity);
CREATE INDEX idx_alerts_category ON alerts(category);
CREATE INDEX idx_alerts_triggered ON alerts(triggered_at);

-- ============================================================================
-- 16. USERS & ACCESS CONTROL
-- ============================================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(200),
    role VARCHAR(50) DEFAULT 'analyst',  -- admin, analyst, viewer
    organization VARCHAR(200),
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMPTZ,
    preferences JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    key_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100),
    scopes TEXT[] DEFAULT '{}',
    expires_at TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_api_keys_user ON api_keys(user_id);

-- ============================================================================
-- 17. AI/ML MODEL TRACKING
-- ============================================================================

CREATE TABLE ml_models (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    model_type VARCHAR(50),  -- forecasting, pricing, nlp, anomaly_detection, risk_scoring
    version VARCHAR(20),
    metrics JSONB DEFAULT '{}',
    parameters JSONB DEFAULT '{}',
    artifact_path TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    trained_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE ml_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id UUID REFERENCES ml_models(id),
    prediction_type VARCHAR(50),
    input_data JSONB,
    output_data JSONB,
    confidence DECIMAL(4,3),
    airline_id UUID REFERENCES airlines(id),
    country_id UUID REFERENCES countries(id),
    region_id UUID REFERENCES regions(id),
    segment segment_type,
    market_type market_type,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_predictions_model ON ml_predictions(model_id);
CREATE INDEX idx_predictions_type ON ml_predictions(prediction_type);

-- ============================================================================
-- SEED DATA: Regions
-- ============================================================================

INSERT INTO regions (name, code) VALUES
    ('North America', 'NAM'),
    ('Europe', 'EUR'),
    ('Asia Pacific', 'APAC'),
    ('Middle East', 'MEA'),
    ('Africa', 'AFR'),
    ('Latin America', 'LATAM'),
    ('Central Asia', 'CAS');

-- ============================================================================
-- SEED DATA: Key Countries & Regulators
-- ============================================================================

INSERT INTO countries (name, iso_alpha2, iso_alpha3, region_id) VALUES
    ('United States', 'US', 'USA', (SELECT id FROM regions WHERE code = 'NAM')),
    ('India', 'IN', 'IND', (SELECT id FROM regions WHERE code = 'APAC')),
    ('United Kingdom', 'GB', 'GBR', (SELECT id FROM regions WHERE code = 'EUR')),
    ('China', 'CN', 'CHN', (SELECT id FROM regions WHERE code = 'APAC')),
    ('Singapore', 'SG', 'SGP', (SELECT id FROM regions WHERE code = 'APAC')),
    ('United Arab Emirates', 'AE', 'ARE', (SELECT id FROM regions WHERE code = 'MEA')),
    ('Germany', 'DE', 'DEU', (SELECT id FROM regions WHERE code = 'EUR')),
    ('France', 'FR', 'FRA', (SELECT id FROM regions WHERE code = 'EUR')),
    ('Japan', 'JP', 'JPN', (SELECT id FROM regions WHERE code = 'APAC')),
    ('Australia', 'AU', 'AUS', (SELECT id FROM regions WHERE code = 'APAC'));

INSERT INTO regulators (name, code, country_id, website_url) VALUES
    ('Federal Aviation Administration', 'FAA', (SELECT id FROM countries WHERE iso_alpha2 = 'US'), 'https://www.faa.gov'),
    ('Directorate General of Civil Aviation', 'DGCA', (SELECT id FROM countries WHERE iso_alpha2 = 'IN'), 'https://www.dgca.gov.in'),
    ('European Union Aviation Safety Agency', 'EASA', NULL, 'https://www.easa.europa.eu'),
    ('Eurocontrol', 'EUROCONTROL', NULL, 'https://www.eurocontrol.int'),
    ('Civil Aviation Authority', 'CAA', (SELECT id FROM countries WHERE iso_alpha2 = 'GB'), 'https://www.caa.co.uk'),
    ('Civil Aviation Administration of China', 'CAAC', (SELECT id FROM countries WHERE iso_alpha2 = 'CN'), 'http://www.caac.gov.cn'),
    ('Civil Aviation Authority of Singapore', 'CAAS', (SELECT id FROM countries WHERE iso_alpha2 = 'SG'), 'https://www.caas.gov.sg'),
    ('General Civil Aviation Authority', 'GCAA', (SELECT id FROM countries WHERE iso_alpha2 = 'AE'), 'https://www.gcaa.gov.ae'),
    ('International Civil Aviation Organization', 'ICAO', NULL, 'https://www.icao.int'),
    ('International Air Transport Association', 'IATA', NULL, 'https://www.iata.org');

-- Set region_id for regional regulators
UPDATE regulators SET region_id = (SELECT id FROM regions WHERE code = 'EUR') WHERE code IN ('EASA', 'EUROCONTROL');
