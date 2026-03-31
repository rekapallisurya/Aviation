# Aviation Intelligence Platform — Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          CLIENTS                                        │
│   Browser (Next.js 14)  │  Mobile (future)  │  3rd-party API consumers  │
└──────────────┬──────────────────────────────────────────────────────────┘
               │ HTTPS
┌──────────────▼──────────────────────────────────────────────────────────┐
│                     LOAD BALANCER (ALB / Ingress)                       │
└──────────────┬──────────────────────────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────────────────┐
│                     API GATEWAY (port 8000)                             │
│  ┌─────────────────┐  ┌──────────────────┐  ┌───────────────────────┐  │
│  │ Strawberry       │  │ REST Auth         │  │ CORS / Rate-limiting │  │
│  │ GraphQL (/graphql│  │ /api/v1/auth/*    │  │ JWT Middleware       │  │
│  └─────────────────┘  └──────────────────┘  └───────────────────────┘  │
└──┬──────┬──────┬──────┬──────┬─────────────────────────────────────────┘
   │      │      │      │      │
   ▼      ▼      ▼      ▼      ▼
┌──────┐┌──────┐┌──────┐┌──────┐┌──────┐
│Flight││Finan.││Regul.││Suppl.││ AI   │  ← Microservices (FastAPI)
│:8001 ││:8002 ││:8003 ││:8004 ││:8005 │
└──┬───┘└──┬───┘└──┬───┘└──┬───┘└──┬───┘
   │       │       │       │       │
   └───────┴───────┴───┬───┴───────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌──────────────┐ ┌──────────┐ ┌──────────────┐
│ PostgreSQL   │ │  Redis   │ │    Kafka     │
│ + PostGIS    │ │  Cache   │ │  Streaming   │
│ (RDS)        │ │(Elasti.) │ │  (MSK)       │
└──────────────┘ └──────────┘ └──────────────┘
```

## Data Flow (Medallion Architecture)

```
SOURCES                    BRONZE              SILVER              GOLD
┌──────────────┐     ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ OpenSky API  │────▶│ Raw flight   │──▶│ Cleaned,     │──▶│ Aggregated   │
│ FlightAware  │     │ positions    │   │ deduped,     │   │ materialized │
│ Yahoo Finance│────▶│ Raw financial│   │ enriched     │   │ views        │
│ Scrapy (7    │────▶│ Raw policies │   │ with tags    │   │ (KPIs, stats │
│  regulators) │     │ + news HTML  │   │ and FKs      │   │  dashboards) │
│ Kafka streams│────▶│ Event log    │   │              │   │              │
└──────────────┘     └──────────────┘   └──────────────┘   └──────────────┘
                          │                   │                    │
                     Airflow DAGs         Tagging Engine      ML Predictions
                     (6 pipelines)        (auto-classify)    (forecast, NLP)
```

## ML/AI Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                      ML / AI Layer                          │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Demand       │  │ Pricing      │  │ NLP Pipeline     │  │
│  │ Forecasting  │  │ Model        │  │ (spaCy +         │  │
│  │ (Prophet +   │  │ (pyGAM +     │  │  Transformers)   │  │
│  │  XGBoost)    │  │  dynamic     │  │ - Entity extract │  │
│  │              │  │  adjustment) │  │ - Sentiment      │  │
│  └──────────────┘  └──────────────┘  │ - Topic classify │  │
│                                       │ - Impact scoring │  │
│  ┌──────────────────────────┐        └──────────────────┘  │
│  │ Graph Analytics           │                              │
│  │ (NetworkX)                │                              │
│  │ - Hub detection           │                              │
│  │ - Community detection     │                              │
│  │ - Supplier dependency     │                              │
│  │ - Route redundancy        │                              │
│  └──────────────────────────┘                              │
└─────────────────────────────────────────────────────────────┘
```

## Frontend Architecture

```
Next.js 14 (App Router)
├── layout.tsx (Providers: React Query)
├── dashboard/page.tsx     ← KPIs, charts, alerts, news
├── airlines/page.tsx      ← Airline table, risk, financials
├── regulators/page.tsx    ← Policy tracker, alerts, regulator cards
├── financials/page.tsx    ← Revenue, profit, anomalies
├── suppliers/page.tsx     ← Supply chain, MRO events, parts
└── geo/page.tsx           ← MapLibre GL map, airport markers, routes

Components:
├── layout/    → Sidebar, Header, DashboardLayout
├── cards/     → StatCard, AlertCard, NewsCard
├── charts/    → TimeSeriesChart, PieChart, BarChart (Plotly)
├── filters/   → GlobalFilterBar (region/country/regulator/segment/date)
└── maps/      → GeoMap (MapLibre GL + GeoJSON layers)
```

## Infrastructure Topology

```
┌───────────────────────────── AWS ──────────────────────────────┐
│                                                                 │
│  ┌─────────────┐      ┌──────────────────────────────────────┐ │
│  │    ALB       │─────▶│          ECS Cluster                 │ │
│  │ (HTTPS:443) │      │  ┌─────────┐ ┌─────────┐ ┌────────┐│ │
│  └─────────────┘      │  │ Gateway │ │Services │ │Frontend││ │
│                        │  │ (2 rep.)│ │(2 each) │ │(2 rep.)││ │
│                        │  └────┬────┘ └────┬────┘ └────────┘│ │
│                        └───────┼───────────┼─────────────────┘ │
│                                │           │                    │
│  ┌──────────────┐    ┌────────▼───────────▼────────┐          │
│  │ ElastiCache  │    │      RDS PostgreSQL 16      │          │
│  │ Redis 7      │    │      (Multi-AZ, encrypted)  │          │
│  │ (2 nodes)    │    │                              │          │
│  └──────────────┘    └─────────────────────────────┘          │
│                                                                 │
│  ┌──────────────┐    ┌──────────────────────────┐             │
│  │ MSK (Kafka)  │    │ S3 (Terraform state,     │             │
│  │              │    │    ML models, data lake)  │             │
│  └──────────────┘    └──────────────────────────┘             │
└─────────────────────────────────────────────────────────────────┘
```

## Database Schema (Core Tables)

| Table                  | Purpose                              |
| ---------------------- | ------------------------------------ |
| `regions`              | 7 world regions                      |
| `countries`            | Country entities (with ISO/region)    |
| `regulators`           | FAA, DGCA, EASA, etc. (10 seeded)   |
| `airports`             | PostGIS point geometry + ICAO/IATA   |
| `airlines`             | Carriers with segment, fleet, HQ     |
| `flights`              | Individual flights with status       |
| `routes`               | Origin→Destination with frequency    |
| `policies`             | Regulatory directives                |
| `financials`           | Airline financial statements         |
| `news`                 | Scraped aviation news articles       |
| `suppliers`            | OEM / MRO / parts suppliers          |
| `spare_parts`          | Parts inventory per supplier         |
| `mro_events`           | Maintenance events                   |
| `supplier_airline_links`| Many-to-many supplier↔airline       |
| `alerts`               | System & anomaly alerts              |
| `users` / `api_keys`   | Auth & API key management           |
| `ml_models` / `ml_predictions` | ML model registry & output   |

## Regulators Tracked

| Code         | Name                                    | Country        |
| ------------ | --------------------------------------- | -------------- |
| FAA          | Federal Aviation Administration         | United States  |
| DGCA         | Directorate General of Civil Aviation   | India          |
| EASA         | European Union Aviation Safety Agency   | EU             |
| EUROCONTROL  | European Organisation for Safety of AN  | EU             |
| CAA          | Civil Aviation Authority                | United Kingdom |
| CAAC         | Civil Aviation Admin of China           | China          |
| CAAS         | Civil Aviation Authority of Singapore   | Singapore      |
| GCAA         | General Civil Aviation Authority        | UAE            |
| ICAO         | International Civil Aviation Org        | International  |
| IATA         | International Air Transport Association | International  |

## Quick Start

```bash
# 1. Start everything with Docker Compose
cd infrastructure/docker
docker compose up -d

# 2. Access the platform
# Frontend:  http://localhost:3000
# Gateway:   http://localhost:8000
# GraphQL:   http://localhost:8000/graphql
# Airflow:   http://localhost:8080

# 3. Run database migrations
psql $DATABASE_URL -f database/schemas/001_core_tables.sql
psql $DATABASE_URL -f database/migrations/001_initial_schema.sql
```
