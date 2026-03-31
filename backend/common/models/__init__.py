"""SQLAlchemy ORM models — maps to Gold-layer schema."""
import uuid
from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, BigInteger, Boolean, Float, Numeric,
    DateTime, Date, ForeignKey, Index, ARRAY, JSON,
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.common.db import Base

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Enums
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
import enum

class SegmentType(str, enum.Enum):
    passenger = "passenger"
    cargo = "cargo"
    mro_services = "mro"
    general_aviation = "general_aviation"
    military = "military"

class MarketType(str, enum.Enum):
    primary = "primary"
    secondary = "secondary"
    emerging = "emerging"

class DataCategory(str, enum.Enum):
    safety = "safety"
    finance = "finance"
    operations = "operations"
    policy = "policy"
    traffic = "traffic"
    maintenance = "maintenance"

class AlertSeverity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Base mixin
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Region
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Region(Base):
    __tablename__ = "regions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    countries: Mapped[list["Country"]] = relationship(back_populates="region")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Country
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Country(Base):
    __tablename__ = "countries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    iso_alpha2: Mapped[str] = mapped_column(String(2), unique=True)
    iso_alpha3: Mapped[str] = mapped_column(String(3), unique=True)
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    region: Mapped[Optional["Region"]] = relationship(back_populates="countries")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Regulator
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Regulator(Base, TimestampMixin):
    __tablename__ = "regulators"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200))
    code: Mapped[str] = mapped_column(String(20), unique=True)
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    website_url: Mapped[Optional[str]] = mapped_column(Text)
    scrape_config: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    policies: Mapped[list["Policy"]] = relationship(back_populates="regulator")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Airport
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Airport(Base, TimestampMixin):
    __tablename__ = "airports"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iata_code: Mapped[Optional[str]] = mapped_column(String(3), unique=True)
    icao_code: Mapped[Optional[str]] = mapped_column(String(4), unique=True)
    name: Mapped[str] = mapped_column(String(300))
    city: Mapped[Optional[str]] = mapped_column(String(200))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    elevation_ft: Mapped[Optional[int]] = mapped_column(Integer)
    timezone: Mapped[Optional[str]] = mapped_column(String(50))
    airport_type: Mapped[Optional[str]] = mapped_column(String(50))
    runway_count: Mapped[Optional[int]] = mapped_column(Integer)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Airline
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Airline(Base, TimestampMixin):
    __tablename__ = "airlines"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(300))
    iata_code: Mapped[Optional[str]] = mapped_column(String(2))
    icao_code: Mapped[Optional[str]] = mapped_column(String(3))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="passenger")
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="primary")
    alliance: Mapped[Optional[str]] = mapped_column(String(50))
    fleet_size: Mapped[Optional[int]] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    founded_year: Mapped[Optional[int]] = mapped_column(Integer)
    stock_ticker: Mapped[Optional[str]] = mapped_column(String(20))
    website_url: Mapped[Optional[str]] = mapped_column(Text)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)

    financials: Mapped[list["Financial"]] = relationship(back_populates="airline")
    routes: Mapped[list["Route"]] = relationship(back_populates="airline")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Flight
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Flight(Base):
    __tablename__ = "flights"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flight_number: Mapped[str] = mapped_column(String(20))
    airline_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airlines.id"))
    origin_airport_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airports.id"))
    destination_airport_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airports.id"))
    scheduled_departure: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    actual_departure: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    scheduled_arrival: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    actual_arrival: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    status: Mapped[Optional[str]] = mapped_column(String(30))
    aircraft_type: Mapped[Optional[str]] = mapped_column(String(50))
    aircraft_registration: Mapped[Optional[str]] = mapped_column(String(20))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="passenger")
    delay_minutes: Mapped[int] = mapped_column(Integer, default=0)
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="primary")
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Route
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Route(Base, TimestampMixin):
    __tablename__ = "routes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    airline_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airlines.id"))
    origin_airport_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airports.id"))
    destination_airport_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airports.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="passenger")
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="primary")
    frequency_weekly: Mapped[Optional[int]] = mapped_column(Integer)
    avg_load_factor: Mapped[Optional[float]] = mapped_column(Numeric(5, 2))
    avg_fare_usd: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    distance_km: Mapped[Optional[int]] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))

    airline: Mapped[Optional["Airline"]] = relationship(back_populates="routes")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Policy
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Policy(Base, TimestampMixin):
    __tablename__ = "policies"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text)
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    document_type: Mapped[Optional[str]] = mapped_column(String(50))
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    published_date: Mapped[Optional[date]] = mapped_column(Date)
    effective_date: Mapped[Optional[date]] = mapped_column(Date)
    category: Mapped[Optional[str]] = mapped_column(String(30), default="policy")
    segment: Mapped[Optional[str]] = mapped_column(String(30))
    market_type: Mapped[Optional[str]] = mapped_column(String(20))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    full_text: Mapped[Optional[str]] = mapped_column(Text)
    source_url: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[list]] = mapped_column(ARRAY(String), default=list)
    entities: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    sentiment_score: Mapped[Optional[float]] = mapped_column(Numeric(4, 3))
    impact_score: Mapped[Optional[float]] = mapped_column(Numeric(4, 3))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    regulator: Mapped[Optional["Regulator"]] = relationship(back_populates="policies")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Financial
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Financial(Base, TimestampMixin):
    __tablename__ = "financials"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    airline_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airlines.id"))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="passenger")
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="primary")
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    period_type: Mapped[Optional[str]] = mapped_column(String(20))
    revenue_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    operating_income_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    net_income_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    ebitda_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    total_assets_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    total_debt_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    cash_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    passenger_count: Mapped[Optional[int]] = mapped_column(BigInteger)
    cargo_tons: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    load_factor: Mapped[Optional[float]] = mapped_column(Numeric(5, 2))
    stock_price: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    market_cap_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    source: Mapped[Optional[str]] = mapped_column(String(100))
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)

    airline: Mapped[Optional["Airline"]] = relationship(back_populates="financials")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# News
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class News(Base):
    __tablename__ = "news"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text)
    source: Mapped[Optional[str]] = mapped_column(String(200))
    source_url: Mapped[Optional[str]] = mapped_column(Text)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    author: Mapped[Optional[str]] = mapped_column(String(200))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    full_text: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String(30))
    segment: Mapped[Optional[str]] = mapped_column(String(30))
    market_type: Mapped[Optional[str]] = mapped_column(String(20))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    tags: Mapped[Optional[list]] = mapped_column(ARRAY(String), default=list)
    entities: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    sentiment_score: Mapped[Optional[float]] = mapped_column(Numeric(4, 3))
    relevance_score: Mapped[Optional[float]] = mapped_column(Numeric(4, 3))
    is_breaking: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Supplier
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Supplier(Base, TimestampMixin):
    __tablename__ = "suppliers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(300))
    supplier_type: Mapped[Optional[str]] = mapped_column(String(50))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30))
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="primary")
    stock_ticker: Mapped[Optional[str]] = mapped_column(String(20))
    website_url: Mapped[Optional[str]] = mapped_column(Text)
    annual_revenue_usd: Mapped[Optional[float]] = mapped_column(Numeric(15, 2))
    employee_count: Mapped[Optional[int]] = mapped_column(Integer)
    specializations: Mapped[Optional[list]] = mapped_column(ARRAY(String), default=list)
    certifications: Mapped[Optional[list]] = mapped_column(ARRAY(String), default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SparePart
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class SparePart(Base, TimestampMixin):
    __tablename__ = "spare_parts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    part_number: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(200))
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("suppliers.id"))
    aircraft_types: Mapped[Optional[list]] = mapped_column(ARRAY(String), default=list)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    condition: Mapped[Optional[str]] = mapped_column(String(30))
    price_usd: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer)
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="mro")
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="secondary")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MROEvent
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class MROEvent(Base, TimestampMixin):
    __tablename__ = "mro_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    airline_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airlines.id"))
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("suppliers.id"))
    aircraft_registration: Mapped[Optional[str]] = mapped_column(String(20))
    aircraft_type: Mapped[Optional[str]] = mapped_column(String(50))
    event_type: Mapped[Optional[str]] = mapped_column(String(50))
    facility_location: Mapped[Optional[str]] = mapped_column(String(200))
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    estimated_cost_usd: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    actual_cost_usd: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    status: Mapped[Optional[str]] = mapped_column(String(30))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    segment: Mapped[Optional[str]] = mapped_column(String(30), default="mro")
    market_type: Mapped[Optional[str]] = mapped_column(String(20), default="secondary")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# User & Auth
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[Optional[str]] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(50), default="analyst")
    organization: Mapped[Optional[str]] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    preferences: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Alert
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    severity: Mapped[Optional[str]] = mapped_column(String(20), default="medium")
    category: Mapped[Optional[str]] = mapped_column(String(30))
    source_type: Mapped[Optional[str]] = mapped_column(String(50))
    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    country_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("countries.id"))
    region_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regions.id"))
    airline_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("airlines.id"))
    regulator_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("regulators.id"))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
