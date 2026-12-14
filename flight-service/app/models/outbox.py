from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OutboxMessage(Base):
    """Messages waiting for the relay to publish them to Kafka."""

    __tablename__ = "outbox_messages"
    __table_args__ = (
        # partial index so the relay finds pending messages quickly
        Index("idx_outbox_pending", "created_at", postgresql_where=text("status = 'PENDING'")),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    aggregate_type: Mapped[str] = mapped_column(String(50), server_default="FlightReservation")
    aggregate_id: Mapped[UUID]  # reservation id
    # FlightReserved | FlightReservationRejected | FlightCancelled
    event_type: Mapped[str] = mapped_column(String(50))
    topic: Mapped[str] = mapped_column(String(100), server_default="flight.replies")
    message_key: Mapped[str] = mapped_column(String(100))  # booking_id, keeps partition order
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # correlation_id, causation_id, traceparent
    headers: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # PENDING | PUBLISHED | FAILED
    status: Mapped[str] = mapped_column(String(20), server_default="PENDING")
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    published_at: Mapped[datetime | None]
