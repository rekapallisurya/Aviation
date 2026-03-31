"""AI Service — LLM chat, forecasting, NLP, anomaly detection endpoints."""
import uuid
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.db import get_db, init_db, close_db
from backend.common.auth import get_current_user
from backend.common.config import get_settings
from backend.common.models import (
    News, Policy, Financial, Flight, Airline, Alert, User,
)
from backend.common.models.schemas import (
    AskAIRequest, AskAIResponse,
    ForecastRequest, ForecastResponse,
)

settings = get_settings()

app = FastAPI(
    title="Aviation Intel — AI Service",
    version="1.0.0",
    root_path="/api/v1/ai",
)


@app.on_event("startup")
async def startup():
    await init_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()


@app.post("/ask", response_model=AskAIResponse)
async def ask_aviation_ai(
    req: AskAIRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """
    LLM-based 'Ask Aviation AI' — retrieves relevant context
    from DB then generates an answer via OpenAI or local model.
    """
    question = req.question.lower()
    sources = []

    # Retrieve relevant news
    news_result = await db.execute(
        select(News)
        .where(News.title.ilike(f"%{question[:50]}%"))
        .order_by(News.published_at.desc().nullslast())
        .limit(5)
    )
    for n in news_result.scalars().all():
        sources.append({
            "type": "news",
            "title": n.title,
            "source": n.source,
            "published_at": str(n.published_at) if n.published_at else None,
        })

    # Retrieve relevant policies
    policy_result = await db.execute(
        select(Policy)
        .where(Policy.title.ilike(f"%{question[:50]}%"))
        .order_by(Policy.published_date.desc().nullslast())
        .limit(5)
    )
    for p in policy_result.scalars().all():
        sources.append({
            "type": "policy",
            "title": p.title,
            "regulator_id": str(p.regulator_id) if p.regulator_id else None,
            "published_date": str(p.published_date) if p.published_date else None,
        })

    # Build context for LLM
    context_text = "\n".join([
        f"- [{s['type']}] {s['title']}" for s in sources
    ])

    # Use OpenAI if key available, otherwise use rule-based fallback
    if settings.openai_api_key:
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": (
                        "You are an aviation intelligence assistant. "
                        "Answer questions about airlines, regulations, and aviation markets "
                        "based on the provided context. Be concise and factual."
                    )},
                    {"role": "user", "content": (
                        f"Context:\n{context_text}\n\nQuestion: {req.question}"
                    )},
                ],
                max_tokens=500,
                temperature=0.3,
            )
            answer = response.choices[0].message.content
            confidence = 0.85
        except Exception as e:
            answer = f"AI service temporarily unavailable. Found {len(sources)} relevant sources."
            confidence = 0.3
    else:
        answer = (
            f"Found {len(sources)} relevant sources for your query. "
            f"Configure OPENAI_API_KEY for AI-powered answers."
        )
        confidence = 0.5

    return AskAIResponse(answer=answer, sources=sources, confidence=confidence)


@app.post("/forecast", response_model=ForecastResponse)
async def generate_forecast(
    req: ForecastRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """
    Generate demand/financial forecast using ML models.
    Falls back to simple trend projection if ML models not trained.
    """
    predictions = []

    if req.airline_id:
        result = await db.execute(
            select(Financial)
            .where(Financial.airline_id == req.airline_id)
            .order_by(Financial.period_end.asc())
            .limit(20)
        )
        records = result.scalars().all()

        if len(records) < 3:
            raise HTTPException(status_code=400, detail="Insufficient data for forecasting")

        # Simple linear trend extrapolation (production would use Prophet/XGBoost)
        values = []
        for r in records:
            if req.metric == "passenger_demand":
                values.append(float(r.passenger_count or 0))
            elif req.metric == "revenue":
                values.append(float(r.revenue_usd or 0))
            elif req.metric == "load_factor":
                values.append(float(r.load_factor or 0))
            else:
                values.append(float(r.revenue_usd or 0))

        if not values or all(v == 0 for v in values):
            raise HTTPException(status_code=400, detail="No data for selected metric")

        # Simple trend: avg growth rate
        growth_rates = []
        for i in range(1, len(values)):
            if values[i - 1] > 0:
                growth_rates.append((values[i] - values[i - 1]) / values[i - 1])

        avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else 0
        last_val = values[-1]

        from datetime import timedelta
        base_date = records[-1].period_end

        for i in range(1, req.periods + 1):
            projected = last_val * (1 + avg_growth) ** i
            pred_date = base_date + timedelta(days=30 * i)
            predictions.append({
                "date": str(pred_date),
                "value": round(projected, 2),
                "lower_bound": round(projected * 0.85, 2),
                "upper_bound": round(projected * 1.15, 2),
            })

    return ForecastResponse(
        predictions=predictions,
        model_name="linear_trend_v1",
        confidence_interval=0.85,
        metric=req.metric,
    )


@app.get("/sentiment/summary")
async def sentiment_summary(
    days: int = 30,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Aggregate sentiment from news and policies over given period."""
    from datetime import timedelta

    cutoff = datetime.utcnow() - timedelta(days=days)

    news_sent = await db.execute(
        select(
            func.avg(News.sentiment_score).label("avg"),
            func.count(News.id).label("count"),
        ).where(News.published_at >= cutoff)
    )
    news_row = news_sent.one()

    policy_sent = await db.execute(
        select(
            func.avg(Policy.sentiment_score).label("avg"),
            func.count(Policy.id).label("count"),
        ).where(Policy.published_date >= cutoff.date())
    )
    policy_row = policy_sent.one()

    return {
        "period_days": days,
        "news": {
            "avg_sentiment": round(float(news_row.avg or 0), 3),
            "article_count": news_row.count or 0,
        },
        "policies": {
            "avg_sentiment": round(float(policy_row.avg or 0), 3),
            "policy_count": policy_row.count or 0,
        },
    }


@app.get("/anomalies/")
async def detect_anomalies(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """
    Detect anomalies in recent flight data — high delays, cancellation spikes.
    """
    from datetime import timedelta

    cutoff = datetime.utcnow() - timedelta(days=7)

    # High-delay flights (> 120 min)
    high_delay = await db.execute(
        select(func.count(Flight.id))
        .where(Flight.scheduled_departure >= cutoff, Flight.delay_minutes > 120)
    )
    delay_count = high_delay.scalar() or 0

    # Cancellation rate
    total = await db.execute(
        select(func.count(Flight.id)).where(Flight.scheduled_departure >= cutoff)
    )
    total_flights = total.scalar() or 1
    cancelled = await db.execute(
        select(func.count(Flight.id))
        .where(Flight.scheduled_departure >= cutoff, Flight.status == "cancelled")
    )
    cancel_count = cancelled.scalar() or 0
    cancel_rate = cancel_count / total_flights * 100

    anomalies = []
    if cancel_rate > 5:
        anomalies.append({
            "type": "high_cancellation_rate",
            "value": round(cancel_rate, 1),
            "threshold": 5.0,
            "severity": "high",
        })
    if delay_count > 100:
        anomalies.append({
            "type": "excessive_delays",
            "count": delay_count,
            "threshold": 100,
            "severity": "medium",
        })

    return {
        "period_days": 7,
        "total_flights": total_flights,
        "anomalies": anomalies,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
