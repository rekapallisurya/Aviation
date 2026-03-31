"""
Kafka streaming producer/consumer for real-time aviation data.
"""
import json
import asyncio
from datetime import datetime
from typing import Callable, Optional

from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from backend.common.config import get_settings

settings = get_settings()

# Topic definitions
TOPICS = {
    "flights.realtime": "Real-time flight position updates",
    "flights.status": "Flight status changes (delays, cancellations)",
    "alerts.regulatory": "New regulatory alerts",
    "alerts.financial": "Financial risk alerts",
    "news.raw": "Raw news articles from scrapers",
    "data.ingestion": "Data ingestion events",
}


class AviationProducer:
    """Async Kafka producer for aviation events."""

    def __init__(self):
        self._producer: Optional[AIOKafkaProducer] = None

    async def start(self):
        self._producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
        )
        await self._producer.start()

    async def stop(self):
        if self._producer:
            await self._producer.stop()

    async def send(self, topic: str, value: dict, key: str = None):
        if not self._producer:
            await self.start()
        value["_timestamp"] = datetime.utcnow().isoformat()
        await self._producer.send_and_wait(topic, value=value, key=key)

    async def send_flight_update(self, flight_data: dict):
        await self.send(
            "flights.realtime",
            flight_data,
            key=flight_data.get("flight_number"),
        )

    async def send_alert(self, alert_type: str, alert_data: dict):
        topic = f"alerts.{alert_type}"
        if topic not in TOPICS:
            topic = "alerts.regulatory"
        await self.send(topic, alert_data)

    async def send_news(self, news_data: dict):
        await self.send("news.raw", news_data, key=news_data.get("source"))


class AviationConsumer:
    """Async Kafka consumer for processing aviation events."""

    def __init__(self, topics: list[str], group_id: str = None):
        self._topics = topics
        self._group_id = group_id or settings.kafka_group_id
        self._consumer: Optional[AIOKafkaConsumer] = None
        self._handlers: dict[str, Callable] = {}

    def on(self, topic: str, handler: Callable):
        """Register a handler for a specific topic."""
        self._handlers[topic] = handler

    async def start(self):
        self._consumer = AIOKafkaConsumer(
            *self._topics,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=self._group_id,
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
            auto_offset_reset="latest",
            enable_auto_commit=True,
        )
        await self._consumer.start()

    async def stop(self):
        if self._consumer:
            await self._consumer.stop()

    async def consume(self):
        """Start consuming messages and dispatching to handlers."""
        if not self._consumer:
            await self.start()

        try:
            async for msg in self._consumer:
                handler = self._handlers.get(msg.topic)
                if handler:
                    try:
                        await handler(msg.value)
                    except Exception as e:
                        print(f"Error processing message from {msg.topic}: {e}")
        finally:
            await self.stop()


# Example usage for flight status processing
async def process_flight_status(data: dict):
    """Handler for flight status change events."""
    flight_number = data.get("flight_number")
    status = data.get("status")
    delay = data.get("delay_minutes", 0)

    # Auto-generate alerts for significant events
    if status == "cancelled":
        producer = AviationProducer()
        await producer.start()
        await producer.send_alert("financial", {
            "type": "route_disruption",
            "flight_number": flight_number,
            "severity": "high",
            "message": f"Flight {flight_number} cancelled",
        })
        await producer.stop()
    elif delay and delay > 120:
        producer = AviationProducer()
        await producer.start()
        await producer.send_alert("regulatory", {
            "type": "excessive_delay",
            "flight_number": flight_number,
            "delay_minutes": delay,
            "severity": "medium",
            "message": f"Flight {flight_number} delayed {delay} minutes",
        })
        await producer.stop()


# Singleton producer
aviation_producer = AviationProducer()
