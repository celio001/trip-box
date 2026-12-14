from datetime import datetime
from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.infrastructure.logger import log
from app.models import Flight, FlightReservation, InboxMessage, OutboxMessage

REPLY_EVENTS = {
    "RESERVED": "FlightReserved",
    "REJECTED": "FlightReservationRejected",
    "CANCELLED": "FlightCancelled",
}


class InvalidFlightError(ValueError):
    pass


class DuplicateFlightError(Exception):
    pass


def create_flight(
    db: Session,
    *,
    flight_number: str,
    airline: str,
    origin: str,
    destination: str,
    departure_at: datetime,
    arrival_at: datetime,
    total_seats: int,
    price_cents: int,
    currency: str = "BRL",
) -> Flight:
    """Inserts the flight with every seat available. The caller commits."""
    origin, destination = origin.upper(), destination.upper()

    if any(len(code) != 3 or not code.isalpha() for code in (origin, destination)):
        raise InvalidFlightError("origin and destination must be IATA codes")
    if origin == destination:
        raise InvalidFlightError("origin and destination must differ")
    if departure_at.utcoffset() is None or arrival_at.utcoffset() is None:
        raise InvalidFlightError("departure_at and arrival_at need a timezone")
    if arrival_at <= departure_at:
        raise InvalidFlightError("arrival_at must be after departure_at")
    if total_seats <= 0:
        raise InvalidFlightError("total_seats must be positive")
    if price_cents <= 0:
        raise InvalidFlightError("price_cents must be positive")

    flight = Flight(
        flight_number=flight_number,
        airline=airline,
        origin=origin,
        destination=destination,
        departure_at=departure_at,
        arrival_at=arrival_at,
        total_seats=total_seats,
        available_seats=total_seats,
        price_cents=price_cents,
        currency=currency,
    )
    db.add(flight)
    try:
        db.flush()
    except IntegrityError as error:
        if isinstance(error.orig, UniqueViolation):
            raise DuplicateFlightError(f"{flight_number} at {departure_at.isoformat()}") from error
        raise
    return flight


def reserve_flight(
    db: Session,
    *,
    message_id: UUID,
    booking_id: UUID,
    flight_id: UUID,
    seats: int,
    topic: str,
    partition: int,
    offset: int,
    traceparent: str | None = None,
) -> OutboxMessage | None:
    """Handles a ReserveFlight command. Returns None for a redelivery. The caller commits."""
    context = log.with_field("message.id", message_id).with_field("booking.id", booking_id)

    received = db.scalar(
        insert(InboxMessage)
        .values(
            message_id=message_id,
            message_type="ReserveFlight",
            correlation_id=booking_id,
            payload={"booking_id": str(booking_id), "flight_id": str(flight_id), "seats": seats},
            topic=topic,
            partition=partition,
            offset=offset,
            processed_at=func.now(),
        )
        .on_conflict_do_nothing(index_elements=[InboxMessage.message_id])
        .returning(InboxMessage.message_id)
    )
    if received is None:
        context.with_event("flight-reserve").info("redelivered message ignored")
        return None

    flight = db.get(Flight, flight_id, with_for_update=True, populate_existing=True)

    reservation = db.scalar(
        select(FlightReservation).where(FlightReservation.booking_id == booking_id)
    )

    already_reserved = reservation is not None
    failure_reason = None
    if reservation is None:
        if flight is None:
            failure_reason = "flight not found"
        elif seats <= 0:
            failure_reason = "seats must be positive"
        else:
            if seats > flight.available_seats:
                failure_reason = "not enough seats"
            else:
                flight.available_seats -= seats

            reservation = FlightReservation(
                booking_id=booking_id,
                flight_id=flight.id,
                seats=seats,
                amount_cents=flight.price_cents * seats,
                currency=flight.currency,
                status="REJECTED" if failure_reason else "RESERVED",
                failure_reason=failure_reason,
            )
            db.add(reservation)
            db.flush()

    payload = {"booking_id": str(booking_id), "flight_id": str(flight_id), "seats": seats}
    if reservation is None:
        aggregate_id, status = booking_id, "REJECTED"
        payload["failure_reason"] = failure_reason
    else:
        aggregate_id, status = reservation.id, reservation.status
        payload.update(
            reservation_id=str(reservation.id),
            flight_id=str(reservation.flight_id),
            seats=reservation.seats,
            amount_cents=reservation.amount_cents,
            currency=reservation.currency,
        )
        if reservation.failure_reason:
            payload["failure_reason"] = reservation.failure_reason

    headers = {"correlation_id": str(booking_id), "causation_id": str(message_id)}
    if traceparent:
        headers["traceparent"] = traceparent

    reply = OutboxMessage(
        aggregate_id=aggregate_id,
        event_type=REPLY_EVENTS[status],
        message_key=str(booking_id),
        payload=payload,
        headers=headers,
    )
    db.add(reply)
    db.flush()

    context = (
        context.with_event("flight-reserve", "failure" if status == "REJECTED" else "success")
        .with_field("flight.id", payload["flight_id"])
        .with_field("flight.seats", payload["seats"])
        .with_field("reservation.status", status)
    )
    if reservation is not None:
        context = context.with_field("reservation.id", reservation.id)

    if already_reserved:
        context.info("booking already had a reservation, reply queued again")
    elif status == "REJECTED":
        context.with_field("event.reason", payload["failure_reason"]).warn(
            "flight reservation rejected"
        )
    else:
        context.info("flight reserved")
    return reply
