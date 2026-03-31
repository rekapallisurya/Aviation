"""Flight Service — flight tracking, airport, route analytics."""
import uuid
from datetime import datetime, date
from typing import Optional

from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.config import get_settings
from backend.common.db import get_db, init_db, close_db
from backend.common.auth import get_current_user
from backend.common.cache import cached, cache_invalidate_pattern
from backend.common.models import Flight, Airport, Route, Airline, User
from backend.common.models.schemas import (
    FlightResponse, FlightCreate, FlightStats,
    AirportResponse, FilterParams, PaginatedResponse,
)

settings = get_settings()

app = FastAPI(
    title="Aviation Intel — Flight Service",
    version="1.0.0",
    root_path="/api/v1/flights",
)


@app.on_event("startup")
async def startup():
    await init_db()


@app.on_event("shutdown")
async def shutdown():
    await close_db()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FLIGHTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/", response_model=PaginatedResponse)
async def list_flights(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    airline_id: Optional[uuid.UUID] = None,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    status: Optional[str] = None,
    segment: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Flight)
    count_query = select(func.count(Flight.id))

    filters = []
    if airline_id:
        filters.append(Flight.airline_id == airline_id)
    if status:
        filters.append(Flight.status == status)
    if segment:
        filters.append(Flight.segment == segment)
    if date_from:
        filters.append(Flight.scheduled_departure >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        filters.append(Flight.scheduled_departure <= datetime.combine(date_to, datetime.max.time()))
    if origin:
        sub = select(Airport.id).where(
            or_(Airport.iata_code == origin.upper(), Airport.icao_code == origin.upper())
        ).scalar_subquery()
        filters.append(Flight.origin_airport_id == sub)
    if destination:
        sub = select(Airport.id).where(
            or_(Airport.iata_code == destination.upper(), Airport.icao_code == destination.upper())
        ).scalar_subquery()
        filters.append(Flight.destination_airport_id == sub)

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Flight.scheduled_departure.desc()).offset(offset).limit(page_size)
    )
    flights = result.scalars().all()

    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[FlightResponse.model_validate(f) for f in flights],
    )


@app.get("/{flight_id}", response_model=FlightResponse)
async def get_flight(
    flight_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Flight).where(Flight.id == flight_id))
    flight = result.scalar_one_or_none()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    return FlightResponse.model_validate(flight)


@app.post("/", response_model=FlightResponse, status_code=201)
async def create_flight(
    flight_in: FlightCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    flight = Flight(**flight_in.model_dump())
    db.add(flight)
    await db.flush()
    await db.refresh(flight)
    return FlightResponse.model_validate(flight)


@app.get("/stats/summary", response_model=FlightStats)
async def flight_statistics(
    airline_id: Optional[uuid.UUID] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    filters = []
    if airline_id:
        filters.append(Flight.airline_id == airline_id)
    if date_from:
        filters.append(Flight.scheduled_departure >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        filters.append(Flight.scheduled_departure <= datetime.combine(date_to, datetime.max.time()))

    where_clause = and_(*filters) if filters else True

    total = (await db.execute(select(func.count(Flight.id)).where(where_clause))).scalar() or 0
    cancelled = (await db.execute(
        select(func.count(Flight.id)).where(and_(where_clause, Flight.status == "cancelled"))
    )).scalar() or 0
    avg_delay = (await db.execute(
        select(func.avg(Flight.delay_minutes)).where(and_(where_clause, Flight.delay_minutes > 0))
    )).scalar() or 0

    on_time_pct = ((total - cancelled) / total * 100) if total > 0 else 0

    return FlightStats(
        total_flights=total,
        cancelled_flights=cancelled,
        avg_delay_minutes=round(float(avg_delay), 1),
        on_time_percentage=round(on_time_pct, 1),
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AIRPORTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/airports/", response_model=list[AirportResponse])
async def list_airports(
    country_id: Optional[uuid.UUID] = None,
    airport_type: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=500),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Airport)
    if country_id:
        query = query.where(Airport.country_id == country_id)
    if airport_type:
        query = query.where(Airport.airport_type == airport_type)
    if search:
        query = query.where(
            or_(
                Airport.name.ilike(f"%{search}%"),
                Airport.iata_code == search.upper(),
                Airport.city.ilike(f"%{search}%"),
            )
        )
    result = await db.execute(query.limit(limit))
    return [AirportResponse.model_validate(a) for a in result.scalars().all()]


@app.get("/airports/{airport_id}", response_model=AirportResponse)
async def get_airport(
    airport_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Airport).where(Airport.id == airport_id))
    airport = result.scalar_one_or_none()
    if not airport:
        raise HTTPException(status_code=404, detail="Airport not found")
    return AirportResponse.model_validate(airport)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/routes/", response_model=PaginatedResponse)
async def list_routes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    airline_id: Optional[uuid.UUID] = None,
    segment: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Route)
    count_query = select(func.count(Route.id))
    filters = []
    if airline_id:
        filters.append(Route.airline_id == airline_id)
    if segment:
        filters.append(Route.segment == segment)

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    routes = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[{"id": str(r.id), "airline_id": str(r.airline_id) if r.airline_id else None,
                "segment": r.segment, "distance_km": r.distance_km, "is_active": r.is_active} for r in routes],
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AIRLINES (read-only from flight service)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/airlines/", response_model=PaginatedResponse)
async def list_airlines(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    country_id: Optional[uuid.UUID] = None,
    segment: Optional[str] = None,
    market_type: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Airline)
    count_query = select(func.count(Airline.id))
    filters = [Airline.is_active == True]

    if country_id:
        filters.append(Airline.country_id == country_id)
    if segment:
        filters.append(Airline.segment == segment)
    if market_type:
        filters.append(Airline.market_type == market_type)
    if search:
        filters.append(
            or_(Airline.name.ilike(f"%{search}%"), Airline.iata_code == search.upper())
        )

    query = query.where(and_(*filters))
    count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(Airline.name).offset(offset).limit(page_size))
    airlines = result.scalars().all()

    from backend.common.models.schemas import AirlineResponse
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[AirlineResponse.model_validate(a) for a in airlines],
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
