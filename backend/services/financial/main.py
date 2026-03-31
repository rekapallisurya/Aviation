"""Financial Service — airline financials, stock data, risk scoring."""
import uuid
from datetime import date
from typing import Optional

from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.config import get_settings
from backend.common.db import get_db, init_db, close_db
from backend.common.auth import get_current_user
from backend.common.models import Financial, Airline, User
from backend.common.models.schemas import (
    FinancialResponse, FinancialCreate, PaginatedResponse,
)

app = FastAPI(
    title="Aviation Intel — Financial Service",
    version="1.0.0",
    root_path="/api/v1/financials",
)


@app.on_event("startup")
async def startup():
    await init_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()


@app.get("/", response_model=PaginatedResponse)
async def list_financials(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    airline_id: Optional[uuid.UUID] = None,
    period_type: Optional[str] = None,
    segment: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Financial)
    count_query = select(func.count(Financial.id))
    filters = []

    if airline_id:
        filters.append(Financial.airline_id == airline_id)
    if period_type:
        filters.append(Financial.period_type == period_type)
    if segment:
        filters.append(Financial.segment == segment)
    if date_from:
        filters.append(Financial.period_end >= date_from)
    if date_to:
        filters.append(Financial.period_start <= date_to)

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Financial.period_end.desc()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[FinancialResponse.model_validate(f) for f in items],
    )


@app.get("/{financial_id}", response_model=FinancialResponse)
async def get_financial(
    financial_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Financial).where(Financial.id == financial_id))
    fin = result.scalar_one_or_none()
    if not fin:
        raise HTTPException(status_code=404, detail="Financial record not found")
    return FinancialResponse.model_validate(fin)


@app.post("/", response_model=FinancialResponse, status_code=201)
async def create_financial(
    data: FinancialCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    fin = Financial(**data.model_dump())
    db.add(fin)
    await db.flush()
    await db.refresh(fin)
    return FinancialResponse.model_validate(fin)


@app.get("/airline/{airline_id}/summary")
async def airline_financial_summary(
    airline_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get financial summary for an airline with trend data."""
    result = await db.execute(
        select(Financial)
        .where(Financial.airline_id == airline_id)
        .order_by(Financial.period_end.desc())
        .limit(8)
    )
    records = result.scalars().all()

    if not records:
        raise HTTPException(status_code=404, detail="No financial data found")

    latest = records[0]
    revenue_trend = [
        {"period": str(r.period_end), "revenue": float(r.revenue_usd or 0)}
        for r in reversed(records)
    ]
    income_trend = [
        {"period": str(r.period_end), "net_income": float(r.net_income_usd or 0)}
        for r in reversed(records)
    ]

    return {
        "airline_id": str(airline_id),
        "latest_period": str(latest.period_end),
        "revenue_usd": float(latest.revenue_usd or 0),
        "net_income_usd": float(latest.net_income_usd or 0),
        "ebitda_usd": float(latest.ebitda_usd or 0),
        "load_factor": float(latest.load_factor or 0),
        "stock_price": float(latest.stock_price or 0),
        "market_cap_usd": float(latest.market_cap_usd or 0),
        "revenue_trend": revenue_trend,
        "income_trend": income_trend,
    }


@app.get("/airline/{airline_id}/risk-score")
async def airline_risk_score(
    airline_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Calculate risk score based on financial health indicators."""
    result = await db.execute(
        select(Financial)
        .where(Financial.airline_id == airline_id)
        .order_by(Financial.period_end.desc())
        .limit(4)
    )
    records = result.scalars().all()

    if not records:
        raise HTTPException(status_code=404, detail="No financial data")

    latest = records[0]
    risk_factors = {}
    risk_score = 50  # baseline

    # Revenue trend check
    if len(records) >= 2:
        prev_rev = float(records[1].revenue_usd or 0)
        curr_rev = float(latest.revenue_usd or 0)
        if prev_rev > 0:
            rev_change = (curr_rev - prev_rev) / prev_rev
            if rev_change < -0.1:
                risk_score += 15
                risk_factors["revenue_decline"] = f"{rev_change:.1%}"
            elif rev_change > 0.1:
                risk_score -= 10
                risk_factors["revenue_growth"] = f"{rev_change:.1%}"

    # Profitability check
    net_income = float(latest.net_income_usd or 0)
    if net_income < 0:
        risk_score += 20
        risk_factors["net_loss"] = True

    # Debt check
    total_debt = float(latest.total_debt_usd or 0)
    total_assets = float(latest.total_assets_usd or 1)
    debt_ratio = total_debt / total_assets if total_assets > 0 else 0
    if debt_ratio > 0.7:
        risk_score += 15
        risk_factors["high_debt_ratio"] = round(debt_ratio, 2)

    # Load factor check
    load = float(latest.load_factor or 0)
    if load < 70:
        risk_score += 10
        risk_factors["low_load_factor"] = load

    risk_score = max(0, min(100, risk_score))
    risk_level = "low" if risk_score < 30 else "medium" if risk_score < 60 else "high" if risk_score < 80 else "critical"

    return {
        "airline_id": str(airline_id),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "risk_factors": risk_factors,
    }


@app.get("/market/overview")
async def market_overview(
    segment: Optional[str] = None,
    region_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Aggregate market financial overview."""
    filters = []
    if segment:
        filters.append(Financial.segment == segment)
    if region_id:
        filters.append(Financial.region_id == region_id)

    where = and_(*filters) if filters else True

    agg = await db.execute(
        select(
            func.sum(Financial.revenue_usd).label("total_revenue"),
            func.avg(Financial.load_factor).label("avg_load_factor"),
            func.count(func.distinct(Financial.airline_id)).label("airline_count"),
        ).where(where)
    )
    row = agg.one()
    return {
        "total_revenue_usd": float(row.total_revenue or 0),
        "avg_load_factor": round(float(row.avg_load_factor or 0), 1),
        "airline_count": row.airline_count or 0,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
