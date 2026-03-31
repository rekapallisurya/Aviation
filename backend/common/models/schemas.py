"""Pydantic schemas for API request/response validation."""
import uuid
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


# ━━━ Base schemas ━━━
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)

class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    items: list

class FilterParams(BaseModel):
    country: Optional[str] = None
    region: Optional[str] = None
    regulator: Optional[str] = None
    airline: Optional[str] = None
    segment: Optional[str] = None
    market_type: Optional[str] = None
    category: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    search: Optional[str] = None


# ━━━ Airline ━━━
class AirlineBase(BaseModel):
    name: str
    iata_code: Optional[str] = None
    icao_code: Optional[str] = None
    segment: str = "passenger"
    market_type: str = "primary"
    alliance: Optional[str] = None
    fleet_size: Optional[int] = None
    stock_ticker: Optional[str] = None

class AirlineCreate(AirlineBase):
    country_id: Optional[uuid.UUID] = None
    region_id: Optional[uuid.UUID] = None
    regulator_id: Optional[uuid.UUID] = None

class AirlineResponse(AirlineBase):
    id: uuid.UUID
    country_id: Optional[uuid.UUID] = None
    region_id: Optional[uuid.UUID] = None
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class AirlineSummary(BaseModel):
    id: uuid.UUID
    name: str
    iata_code: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    segment: str
    market_type: str
    fleet_size: Optional[int] = None
    route_count: int = 0
    latest_revenue_usd: float = 0
    latest_load_factor: float = 0


# ━━━ Flight ━━━
class FlightBase(BaseModel):
    flight_number: str
    scheduled_departure: Optional[datetime] = None
    scheduled_arrival: Optional[datetime] = None
    aircraft_type: Optional[str] = None
    segment: str = "passenger"

class FlightCreate(FlightBase):
    airline_id: Optional[uuid.UUID] = None
    origin_airport_id: Optional[uuid.UUID] = None
    destination_airport_id: Optional[uuid.UUID] = None

class FlightResponse(FlightBase):
    id: uuid.UUID
    airline_id: Optional[uuid.UUID] = None
    status: Optional[str] = None
    actual_departure: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None
    delay_minutes: int = 0
    created_at: datetime
    class Config:
        from_attributes = True

class FlightStats(BaseModel):
    total_flights: int
    cancelled_flights: int
    avg_delay_minutes: float
    on_time_percentage: float


# ━━━ Airport ━━━
class AirportResponse(BaseModel):
    id: uuid.UUID
    iata_code: Optional[str] = None
    icao_code: Optional[str] = None
    name: str
    city: Optional[str] = None
    country_id: Optional[uuid.UUID] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    airport_type: Optional[str] = None
    class Config:
        from_attributes = True


# ━━━ Regulator / Policy ━━━
class RegulatorResponse(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    country_id: Optional[uuid.UUID] = None
    region_id: Optional[uuid.UUID] = None
    website_url: Optional[str] = None
    is_active: bool
    class Config:
        from_attributes = True

class PolicyBase(BaseModel):
    title: str
    document_type: Optional[str] = None
    reference_number: Optional[str] = None
    published_date: Optional[date] = None
    effective_date: Optional[date] = None
    category: str = "policy"
    summary: Optional[str] = None
    source_url: Optional[str] = None

class PolicyCreate(PolicyBase):
    regulator_id: Optional[uuid.UUID] = None
    country_id: Optional[uuid.UUID] = None
    full_text: Optional[str] = None

class PolicyResponse(PolicyBase):
    id: uuid.UUID
    regulator_id: Optional[uuid.UUID] = None
    country_id: Optional[uuid.UUID] = None
    tags: list[str] = []
    sentiment_score: Optional[float] = None
    impact_score: Optional[float] = None
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True


# ━━━ Financial ━━━
class FinancialBase(BaseModel):
    period_start: date
    period_end: date
    period_type: Optional[str] = None
    revenue_usd: Optional[float] = None
    operating_income_usd: Optional[float] = None
    net_income_usd: Optional[float] = None
    ebitda_usd: Optional[float] = None
    load_factor: Optional[float] = None
    stock_price: Optional[float] = None
    market_cap_usd: Optional[float] = None

class FinancialCreate(FinancialBase):
    airline_id: uuid.UUID
    source: Optional[str] = None

class FinancialResponse(FinancialBase):
    id: uuid.UUID
    airline_id: Optional[uuid.UUID] = None
    country_id: Optional[uuid.UUID] = None
    segment: Optional[str] = None
    source: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True


# ━━━ News ━━━
class NewsBase(BaseModel):
    title: str
    source: Optional[str] = None
    source_url: Optional[str] = None
    published_at: Optional[datetime] = None
    summary: Optional[str] = None
    category: Optional[str] = None

class NewsCreate(NewsBase):
    full_text: Optional[str] = None
    country_id: Optional[uuid.UUID] = None
    regulator_id: Optional[uuid.UUID] = None

class NewsResponse(NewsBase):
    id: uuid.UUID
    country_id: Optional[uuid.UUID] = None
    region_id: Optional[uuid.UUID] = None
    tags: list[str] = []
    sentiment_score: Optional[float] = None
    relevance_score: Optional[float] = None
    is_breaking: bool = False
    created_at: datetime
    class Config:
        from_attributes = True


# ━━━ Supplier ━━━
class SupplierBase(BaseModel):
    name: str
    supplier_type: Optional[str] = None
    segment: Optional[str] = None
    stock_ticker: Optional[str] = None

class SupplierCreate(SupplierBase):
    country_id: Optional[uuid.UUID] = None
    specializations: list[str] = []
    certifications: list[str] = []

class SupplierResponse(SupplierBase):
    id: uuid.UUID
    country_id: Optional[uuid.UUID] = None
    region_id: Optional[uuid.UUID] = None
    annual_revenue_usd: Optional[float] = None
    employee_count: Optional[int] = None
    specializations: list[str] = []
    certifications: list[str] = []
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True


# ━━━ Spare Part ━━━
class SparePartResponse(BaseModel):
    id: uuid.UUID
    part_number: str
    description: Optional[str] = None
    manufacturer: Optional[str] = None
    category: Optional[str] = None
    condition: Optional[str] = None
    price_usd: Optional[float] = None
    lead_time_days: Optional[int] = None
    class Config:
        from_attributes = True


# ━━━ MRO Event ━━━
class MROEventResponse(BaseModel):
    id: uuid.UUID
    airline_id: Optional[uuid.UUID] = None
    supplier_id: Optional[uuid.UUID] = None
    aircraft_type: Optional[str] = None
    event_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[str] = None
    estimated_cost_usd: Optional[float] = None
    class Config:
        from_attributes = True


# ━━━ Alert ━━━
class AlertResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str] = None
    severity: str
    category: Optional[str] = None
    source_type: Optional[str] = None
    is_read: bool
    triggered_at: datetime
    class Config:
        from_attributes = True


# ━━━ Auth ━━━
class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: Optional[str] = None
    organization: Optional[str] = None

class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str] = None
    role: str
    organization: Optional[str] = None
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class LoginRequest(BaseModel):
    email: str
    password: str


# ━━━ Dashboard ━━━
class DashboardSummary(BaseModel):
    total_airlines: int
    total_airports: int
    total_flights_today: int
    total_policies: int
    total_suppliers: int
    active_alerts: int
    avg_delay_minutes: float
    recent_news: list[NewsResponse]
    recent_alerts: list[AlertResponse]


# ━━━ AI ━━━
class AskAIRequest(BaseModel):
    question: str
    context_filters: Optional[FilterParams] = None

class AskAIResponse(BaseModel):
    answer: str
    sources: list[dict] = []
    confidence: float

class ForecastRequest(BaseModel):
    airline_id: Optional[uuid.UUID] = None
    route_id: Optional[uuid.UUID] = None
    metric: str = "passenger_demand"
    periods: int = 30

class ForecastResponse(BaseModel):
    predictions: list[dict]
    model_name: str
    confidence_interval: float
    metric: str
