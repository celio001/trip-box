from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Flight(Base):
    """Flight catalog."""

    __tablename__ = "flights"
    __table_args__ = (
        UniqueConstraint("flight_number", "departure_at"),
        CheckConstraint("total_seats > 0"),
        CheckConstraint("available_seats >= 0"),
        CheckConstraint("available_seats <= total_seats"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    flight_number: Mapped[str] = mapped_column(String(10))
    airline: Mapped[str] = mapped_column(String(50))
    origin: Mapped[str] = mapped_column(CHAR(3))  # IATA code
    destination: Mapped[str] = mapped_column(CHAR(3))  # IATA code
    departure_at: Mapped[datetime]
    arrival_at: Mapped[datetime]
    total_seats: Mapped[int]
    available_seats: Mapped[int]
    price_cents: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(CHAR(3), server_default="BRL")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class FlightReservation(Base):
    """Reservation created from a saga command."""

    __tablename__ = "flight_reservations"
    __table_args__ = (CheckConstraint("seats > 0"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    booking_id: Mapped[UUID] = mapped_column(unique=True)  # saga id, set by the orchestrator
    flight_id: Mapped[UUID] = mapped_column(ForeignKey("flights.id"))
    seats: Mapped[int]
    amount_cents: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(CHAR(3))
    status: Mapped[str] = mapped_column(String(20))  # RESERVED | REJECTED | CANCELLED
    failure_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class ReservationPassenger(Base):
    __tablename__ = "reservation_passengers"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    reservation_id: Mapped[UUID] = mapped_column(ForeignKey("flight_reservations.id"))
    full_name: Mapped[str] = mapped_column(String(150))
    document_number: Mapped[str] = mapped_column(String(30))
    birth_date: Mapped[date | None]
