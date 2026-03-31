"""Supplier Service — OEM/MRO/spare parts ecosystem."""
import uuid
from typing import Optional

from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.db import get_db, init_db, close_db
from backend.common.auth import get_current_user
from backend.common.models import Supplier, SparePart, MROEvent, User
from backend.common.models.schemas import (
    SupplierResponse, SupplierCreate, SparePartResponse,
    MROEventResponse, PaginatedResponse,
)

app = FastAPI(
    title="Aviation Intel — Supplier Service",
    version="1.0.0",
    root_path="/api/v1/suppliers",
)


@app.on_event("startup")
async def startup():
    await init_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()


# ━━━ Suppliers ━━━

@app.get("/", response_model=PaginatedResponse)
async def list_suppliers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    supplier_type: Optional[str] = None,
    country_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(Supplier).where(Supplier.is_active == True)
    count_query = select(func.count(Supplier.id)).where(Supplier.is_active == True)
    filters = []

    if supplier_type:
        filters.append(Supplier.supplier_type == supplier_type)
    if country_id:
        filters.append(Supplier.country_id == country_id)
    if search:
        filters.append(Supplier.name.ilike(f"%{search}%"))

    if filters:
        combined = and_(*filters)
        query = query.where(combined)
        count_query = count_query.where(combined)

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(Supplier.name).offset(offset).limit(page_size))
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[SupplierResponse.model_validate(s) for s in items],
    )


@app.get("/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    result = await db.execute(select(Supplier).where(Supplier.id == supplier_id))
    supplier = result.scalar_one_or_none()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return SupplierResponse.model_validate(supplier)


@app.post("/", response_model=SupplierResponse, status_code=201)
async def create_supplier(
    data: SupplierCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    supplier = Supplier(**data.model_dump())
    db.add(supplier)
    await db.flush()
    await db.refresh(supplier)
    return SupplierResponse.model_validate(supplier)


# ━━━ Spare Parts ━━━

@app.get("/parts/", response_model=PaginatedResponse)
async def list_spare_parts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    supplier_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    condition: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(SparePart)
    count_query = select(func.count(SparePart.id))
    filters = []

    if supplier_id:
        filters.append(SparePart.supplier_id == supplier_id)
    if category:
        filters.append(SparePart.category == category)
    if condition:
        filters.append(SparePart.condition == condition)
    if search:
        filters.append(
            or_(
                SparePart.part_number.ilike(f"%{search}%"),
                SparePart.description.ilike(f"%{search}%"),
            )
        )

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[SparePartResponse.model_validate(p) for p in items],
    )


# ━━━ MRO Events ━━━

@app.get("/mro-events/", response_model=PaginatedResponse)
async def list_mro_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    airline_id: Optional[uuid.UUID] = None,
    supplier_id: Optional[uuid.UUID] = None,
    event_type: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = select(MROEvent)
    count_query = select(func.count(MROEvent.id))
    filters = []

    if airline_id:
        filters.append(MROEvent.airline_id == airline_id)
    if supplier_id:
        filters.append(MROEvent.supplier_id == supplier_id)
    if event_type:
        filters.append(MROEvent.event_type == event_type)
    if status:
        filters.append(MROEvent.status == status)

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(MROEvent.start_date.desc().nullslast()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()

    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
        items=[MROEventResponse.model_validate(e) for e in items],
    )


@app.get("/ecosystem/overview")
async def ecosystem_overview(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Aggregate supplier ecosystem stats."""
    supplier_count = (await db.execute(
        select(func.count(Supplier.id)).where(Supplier.is_active == True)
    )).scalar() or 0

    type_breakdown = await db.execute(
        select(Supplier.supplier_type, func.count(Supplier.id))
        .where(Supplier.is_active == True)
        .group_by(Supplier.supplier_type)
    )

    parts_count = (await db.execute(select(func.count(SparePart.id)))).scalar() or 0

    active_mro = (await db.execute(
        select(func.count(MROEvent.id)).where(MROEvent.status == "in_progress")
    )).scalar() or 0

    return {
        "total_suppliers": supplier_count,
        "supplier_types": {row[0]: row[1] for row in type_breakdown.all()},
        "total_spare_parts": parts_count,
        "active_mro_events": active_mro,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
