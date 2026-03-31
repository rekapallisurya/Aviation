"""
GraphQL API Gateway — Strawberry + FastAPI.
Aggregates all microservice data through a unified GraphQL schema.
Also serves as the main entry point with REST proxy routes.
"""
import uuid
from datetime import datetime, date
from typing import Optional
from contextlib import asynccontextmanager

import strawberry
from strawberry.fastapi import GraphQLRouter
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.config import get_settings
from backend.common.db import get_db, init_db, close_db, async_session_factory
from backend.common.auth import (
    get_current_user, hash_password, verify_password,
    create_access_token, create_refresh_token,
)
from backend.common.cache import close_redis
from backend.common.models import (
    Airline, Airport, Flight, Route, Regulator, Policy,
    Financial, News, Supplier, SparePart, MROEvent, Alert, User,
)
from backend.common.models.schemas import (
    UserCreate, UserResponse, TokenResponse, LoginRequest,
    DashboardSummary, FilterParams,
)

settings = get_settings()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STRAWBERRY GRAPHQL TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@strawberry.type
class AirlineType:
    id: strawberry.ID
    name: str
    iata_code: Optional[str]
    icao_code: Optional[str]
    segment: Optional[str]
    market_type: Optional[str]
    alliance: Optional[str]
    fleet_size: Optional[int]
    is_active: bool

@strawberry.type
class AirportType:
    id: strawberry.ID
    iata_code: Optional[str]
    icao_code: Optional[str]
    name: str
    city: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    airport_type: Optional[str]

@strawberry.type
class FlightType:
    id: strawberry.ID
    flight_number: str
    status: Optional[str]
    scheduled_departure: Optional[datetime]
    actual_departure: Optional[datetime]
    delay_minutes: int
    segment: Optional[str]

@strawberry.type
class RegulatorType:
    id: strawberry.ID
    name: str
    code: str
    website_url: Optional[str]
    is_active: bool

@strawberry.type
class PolicyType:
    id: strawberry.ID
    title: str
    document_type: Optional[str]
    published_date: Optional[date]
    category: Optional[str]
    summary: Optional[str]
    impact_score: Optional[float]

@strawberry.type
class FinancialType:
    id: strawberry.ID
    period_end: date
    revenue_usd: Optional[float]
    net_income_usd: Optional[float]
    load_factor: Optional[float]
    stock_price: Optional[float]

@strawberry.type
class NewsType:
    id: strawberry.ID
    title: str
    source: Optional[str]
    published_at: Optional[datetime]
    category: Optional[str]
    sentiment_score: Optional[float]

@strawberry.type
class SupplierType:
    id: strawberry.ID
    name: str
    supplier_type: Optional[str]
    is_active: bool

@strawberry.type
class AlertType:
    id: strawberry.ID
    title: str
    severity: Optional[str]
    category: Optional[str]
    triggered_at: datetime

@strawberry.type
class DashboardType:
    total_airlines: int
    total_airports: int
    total_flights_today: int
    total_policies: int
    total_suppliers: int
    active_alerts: int


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUERY ROOT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@strawberry.type
class Query:
    @strawberry.field
    async def airlines(
        self,
        segment: Optional[str] = None,
        market_type: Optional[str] = None,
        limit: int = 50,
    ) -> list[AirlineType]:
        async with async_session_factory() as db:
            query = select(Airline).where(Airline.is_active == True)
            if segment:
                query = query.where(Airline.segment == segment)
            if market_type:
                query = query.where(Airline.market_type == market_type)
            result = await db.execute(query.limit(limit))
            return [
                AirlineType(
                    id=strawberry.ID(str(a.id)), name=a.name,
                    iata_code=a.iata_code, icao_code=a.icao_code,
                    segment=a.segment, market_type=a.market_type,
                    alliance=a.alliance, fleet_size=a.fleet_size,
                    is_active=a.is_active,
                ) for a in result.scalars().all()
            ]

    @strawberry.field
    async def airports(
        self,
        search: Optional[str] = None,
        limit: int = 50,
    ) -> list[AirportType]:
        async with async_session_factory() as db:
            query = select(Airport)
            if search:
                query = query.where(
                    Airport.name.ilike(f"%{search}%") | (Airport.iata_code == search.upper())
                )
            result = await db.execute(query.limit(limit))
            return [
                AirportType(
                    id=strawberry.ID(str(a.id)), iata_code=a.iata_code,
                    icao_code=a.icao_code, name=a.name, city=a.city,
                    latitude=a.latitude, longitude=a.longitude,
                    airport_type=a.airport_type,
                ) for a in result.scalars().all()
            ]

    @strawberry.field
    async def regulators(self) -> list[RegulatorType]:
        async with async_session_factory() as db:
            result = await db.execute(
                select(Regulator).where(Regulator.is_active == True).order_by(Regulator.code)
            )
            return [
                RegulatorType(
                    id=strawberry.ID(str(r.id)), name=r.name, code=r.code,
                    website_url=r.website_url, is_active=r.is_active,
                ) for r in result.scalars().all()
            ]

    @strawberry.field
    async def policies(
        self,
        regulator_code: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 20,
    ) -> list[PolicyType]:
        async with async_session_factory() as db:
            query = select(Policy).where(Policy.is_active == True)
            if regulator_code:
                sub = select(Regulator.id).where(Regulator.code == regulator_code.upper()).scalar_subquery()
                query = query.where(Policy.regulator_id == sub)
            if category:
                query = query.where(Policy.category == category)
            result = await db.execute(
                query.order_by(Policy.published_date.desc().nullslast()).limit(limit)
            )
            return [
                PolicyType(
                    id=strawberry.ID(str(p.id)), title=p.title,
                    document_type=p.document_type, published_date=p.published_date,
                    category=p.category, summary=p.summary,
                    impact_score=float(p.impact_score) if p.impact_score else None,
                ) for p in result.scalars().all()
            ]

    @strawberry.field
    async def news(
        self, category: Optional[str] = None, limit: int = 20,
    ) -> list[NewsType]:
        async with async_session_factory() as db:
            query = select(News)
            if category:
                query = query.where(News.category == category)
            result = await db.execute(
                query.order_by(News.published_at.desc().nullslast()).limit(limit)
            )
            return [
                NewsType(
                    id=strawberry.ID(str(n.id)), title=n.title,
                    source=n.source, published_at=n.published_at,
                    category=n.category,
                    sentiment_score=float(n.sentiment_score) if n.sentiment_score else None,
                ) for n in result.scalars().all()
            ]

    @strawberry.field
    async def dashboard(self) -> DashboardType:
        async with async_session_factory() as db:
            airlines = (await db.execute(select(func.count(Airline.id)))).scalar() or 0
            airports = (await db.execute(select(func.count(Airport.id)))).scalar() or 0
            flights = (await db.execute(
                select(func.count(Flight.id))
                .where(func.date(Flight.scheduled_departure) == date.today())
            )).scalar() or 0
            policies = (await db.execute(select(func.count(Policy.id)))).scalar() or 0
            suppliers = (await db.execute(select(func.count(Supplier.id)))).scalar() or 0
            alerts = (await db.execute(
                select(func.count(Alert.id)).where(Alert.is_read == False, Alert.is_dismissed == False)
            )).scalar() or 0

            return DashboardType(
                total_airlines=airlines,
                total_airports=airports,
                total_flights_today=flights,
                total_policies=policies,
                total_suppliers=suppliers,
                active_alerts=alerts,
            )


schema = strawberry.Schema(query=Query)
graphql_app = GraphQLRouter(schema)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FASTAPI GATEWAY APP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@asynccontextmanager
async def lifespan(application: FastAPI):
    await init_db()
    yield
    await close_db()
    await close_redis()


app = FastAPI(
    title="Aviation Intelligence Platform — API Gateway",
    version="1.0.0",
    description="Unified GraphQL + REST gateway for the Aviation Intelligence Platform",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount GraphQL
app.include_router(graphql_app, prefix="/graphql")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUTH ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/auth/register", response_model=UserResponse, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        organization=data.organization,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return UserResponse.model_validate(user)


@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")

    user.last_login = datetime.utcnow()
    access = create_access_token(str(user.id), user.role)
    refresh = create_refresh_token(str(user.id))

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DASHBOARD AGGREGATE ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/dashboard/summary")
async def dashboard_summary(
    db: AsyncSession = Depends(get_db),
):
    airlines = (await db.execute(select(func.count(Airline.id)))).scalar() or 0
    airports = (await db.execute(select(func.count(Airport.id)))).scalar() or 0
    flights_today = (await db.execute(
        select(func.count(Flight.id))
        .where(func.date(Flight.scheduled_departure) == date.today())
    )).scalar() or 0
    policies = (await db.execute(select(func.count(Policy.id)))).scalar() or 0
    suppliers = (await db.execute(select(func.count(Supplier.id)))).scalar() or 0
    active_alerts = (await db.execute(
        select(func.count(Alert.id)).where(Alert.is_read == False, Alert.is_dismissed == False)
    )).scalar() or 0
    avg_delay = (await db.execute(
        select(func.avg(Flight.delay_minutes))
        .where(func.date(Flight.scheduled_departure) == date.today(), Flight.delay_minutes > 0)
    )).scalar() or 0

    # Recent news
    news_result = await db.execute(
        select(News).order_by(News.published_at.desc().nullslast()).limit(5)
    )
    recent_news = [
        {"id": str(n.id), "title": n.title, "source": n.source, "published_at": str(n.published_at)}
        for n in news_result.scalars().all()
    ]

    # Recent alerts
    alert_result = await db.execute(
        select(Alert)
        .where(Alert.is_dismissed == False)
        .order_by(Alert.triggered_at.desc())
        .limit(5)
    )
    recent_alerts = [
        {"id": str(a.id), "title": a.title, "severity": a.severity, "triggered_at": str(a.triggered_at)}
        for a in alert_result.scalars().all()
    ]

    return {
        "total_airlines": airlines,
        "total_airports": airports,
        "total_flights_today": flights_today,
        "total_policies": policies,
        "total_suppliers": suppliers,
        "active_alerts": active_alerts,
        "avg_delay_minutes": round(float(avg_delay), 1),
        "recent_news": recent_news,
        "recent_alerts": recent_alerts,
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ALERTS & NEWS REST ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/regulators/alerts/")
async def list_alerts(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert)
        .where(Alert.is_dismissed == False)
        .order_by(Alert.triggered_at.desc())
        .limit(limit)
    )
    return [
        {
            "id": str(a.id), "title": a.title, "severity": a.severity,
            "category": a.category, "triggered_at": str(a.triggered_at),
            "is_read": a.is_read,
        }
        for a in result.scalars().all()
    ]


@app.get("/api/v1/regulators/news/")
async def list_news(
    limit: int = 10,
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(News).order_by(News.published_at.desc().nullslast())
    if category:
        query = query.where(News.category == category)
    result = await db.execute(query.limit(limit))
    return [
        {
            "id": str(n.id), "title": n.title, "source": n.source,
            "published_at": str(n.published_at), "category": n.category,
            "sentiment_score": float(n.sentiment_score) if n.sentiment_score else None,
        }
        for n in result.scalars().all()
    ]


@app.get("/api/v1/ai/sentiment/summary")
async def sentiment_summary(
    days: int = 30,
    db: AsyncSession = Depends(get_db),
):
    cutoff = datetime.utcnow() - __import__('datetime').timedelta(days=days)
    result = await db.execute(
        select(
            func.avg(News.sentiment_score),
            func.count(News.id),
        ).where(News.published_at >= cutoff)
    )
    row = result.one()
    avg_score = float(row[0]) if row[0] else 0.5
    total = row[1] or 0
    return {
        "positive": round(avg_score * 100, 1),
        "neutral": round((1 - abs(avg_score - 0.5) * 2) * 100, 1),
        "negative": round((1 - avg_score) * 100, 1),
        "total_articles": total,
    }


@app.get("/api/v1/flights/airlines/")
async def list_airlines(
    segment: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(Airline).where(Airline.is_active == True)
    if segment:
        query = query.where(Airline.segment == segment)
    result = await db.execute(query.limit(limit))
    return [
        {
            "id": str(a.id), "name": a.name, "iata_code": a.iata_code,
            "icao_code": a.icao_code, "segment": a.segment,
            "market_type": a.market_type, "alliance": a.alliance,
            "fleet_size": a.fleet_size, "is_active": a.is_active,
        }
        for a in result.scalars().all()
    ]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEALTH CHECK
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.app_version}


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "graphql": "/graphql",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
