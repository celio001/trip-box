from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InboxMessage(Base):
    """Kafka messages already received, for idempotent consumption."""

    __tablename__ = "inbox_messages"

    message_id: Mapped[UUID] = mapped_column(primary_key=True)  # Kafka header id
    message_type: Mapped[str] = mapped_column(String(50))  # ReserveFlight | CancelFlight
    correlation_id: Mapped[UUID]  # booking_id / saga_id
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    topic: Mapped[str] = mapped_column(String(100))
    partition: Mapped[int]
    offset: Mapped[int] = mapped_column(BigInteger)
    # PROCESSED | FAILED
    status: Mapped[str] = mapped_column(String(20), server_default="PROCESSED")
    received_at: Mapped[datetime] = mapped_column(server_default=func.now())
    processed_at: Mapped[datetime | None]
