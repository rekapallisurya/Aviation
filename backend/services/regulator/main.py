"""Regulator Service — regulatory tracking, policy management, news."""
import uuid
from datetime import date
from typing import Optional

from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.config import get_settings
from backend.common.db import get_db, init_db, close_db
from backend.common.auth import get_current_user
from backend.common.models import Regulator, Policy, News, Alert, User
from backend.common.models.schemas import (
    RegulatorResponse, PolicyResponse, PolicyCreate,
    NewsResponse, NewsCreate, AlertResponse,
    PaginatedResponse,
)

app = FastAPI(
    title="Aviation Intel — Regulator Service",
    version="1.0.0",
    root_path="/api/v1/regulators",
)


@app.on_event("startup")
async def startup():
    await init_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REGULATORS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/", response_model=list[RegulatorResponse])
async def list_regulators(
    is_active: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Regulator).where(Regulator.is_active == is_active).order_by(Regulator.code)
    )
    return [RegulatorResponse.model_validate(r) for r in result.scalars().all()]


@app.get("/{regulator_id}", response_model=RegulatorResponse)
async def get_regulator(
    regulator_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Regulator).where(Regulator.id == regulator_id))
    reg = result.scalar_one_or_none()
    if not reg:
        raise HTTPException(status_code=404, detail="Regulator not found")
    return RegulatorResponse.model_validate(reg)


@app.get("/code/{code}", response_model=RegulatorResponse)
async def get_regulator_by_code(
    code: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Regulator).where(Regulator.code == code.upper()))
    reg = result.scalar_one_or_none()
    if not reg:
        raise HTTPException(status_code=404, detail="Regulator not found")
    return RegulatorResponse.model_validate(reg)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POLICIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/policies/", response_model=PaginatedResponse)
async def list_policies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    regulator_id: Optional[uuid.UUID] = None,
    regulator_code: Optional[str] = None,
    country_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    document_type: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Policy)
    count_query = select(func.count(Policy.id))
    filters = [Policy.is_active == True]

    if regulator_id:
        filters.append(Policy.regulator_id == regulator_id)
    if regulator_code:
        sub = select(Regulator.id).where(Regulator.code == regulator_code.upper()).scalar_subquery()
        filters.append(Policy.regulator_id == sub)
    if country_id:
        filters.append(Policy.country_id == country_id)
    if category:
        filters.append(Policy.category == category)
    if document_type:
        filters.append(Policy.document_type == document_type)
    if date_from:
        filters.append(Policy.published_date >= date_from)
    if date_to:
        filters.append(Policy.published_date <= date_to)
    if search:
        filters.append(
            or_(
                Policy.title.ilike(f"%{search}%"),
                Policy.summary.ilike(f"%{search}%"),
            )
        )

    query = query.where(and_(*filters))
    count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Policy.published_date.desc().nullslast()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[PolicyResponse.model_validate(p) for p in items],
    )


@app.get("/policies/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    pol = result.scalar_one_or_none()
    if not pol:
        raise HTTPException(status_code=404, detail="Policy not found")
    return PolicyResponse.model_validate(pol)


@app.post("/policies/", response_model=PolicyResponse, status_code=201)
async def create_policy(
    data: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    policy = Policy(**data.model_dump())
    db.add(policy)
    await db.flush()
    await db.refresh(policy)
    return PolicyResponse.model_validate(policy)


@app.get("/policies/stats/by-regulator")
async def policy_stats_by_regulator(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Policy count per regulator."""
    result = await db.execute(
        select(
            Regulator.code,
            Regulator.name,
            func.count(Policy.id).label("policy_count"),
        )
        .join(Policy, Policy.regulator_id == Regulator.id, isouter=True)
        .group_by(Regulator.code, Regulator.name)
        .order_by(func.count(Policy.id).desc())
    )
    return [
        {"code": row.code, "name": row.name, "policy_count": row.policy_count}
        for row in result.all()
    ]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# NEWS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/news/", response_model=PaginatedResponse)
async def list_news(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    country_id: Optional[uuid.UUID] = None,
    regulator_id: Optional[uuid.UUID] = None,
    segment: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(News)
    count_query = select(func.count(News.id))
    filters = []

    if category:
        filters.append(News.category == category)
    if country_id:
        filters.append(News.country_id == country_id)
    if regulator_id:
        filters.append(News.regulator_id == regulator_id)
    if segment:
        filters.append(News.segment == segment)
    if search:
        filters.append(
            or_(News.title.ilike(f"%{search}%"), News.summary.ilike(f"%{search}%"))
        )

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(News.published_at.desc().nullslast()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[NewsResponse.model_validate(n) for n in items],
    )


@app.post("/news/", response_model=NewsResponse, status_code=201)
async def create_news(
    data: NewsCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    news = News(**data.model_dump())
    db.add(news)
    await db.flush()
    await db.refresh(news)
    return NewsResponse.model_validate(news)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ALERTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/alerts/", response_model=list[AlertResponse])
async def list_alerts(
    severity: Optional[str] = None,
    category: Optional[str] = None,
    is_read: Optional[bool] = None,
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Alert).where(Alert.is_dismissed == False)
    if severity:
        query = query.where(Alert.severity == severity)
    if category:
        query = query.where(Alert.category == category)
    if is_read is not None:
        query = query.where(Alert.is_read == is_read)

    result = await db.execute(
        query.order_by(Alert.triggered_at.desc()).limit(limit)
    )
    return [AlertResponse.model_validate(a) for a in result.scalars().all()]


@app.put("/alerts/{alert_id}/read")
async def mark_alert_read(
    alert_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
