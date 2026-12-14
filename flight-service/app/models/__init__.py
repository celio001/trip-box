# every model must be imported here so Alembic autogenerate sees it
from app.models.base import Base
from app.models.flights import Flight, FlightReservation, ReservationPassenger
from app.models.inbox import InboxMessage
from app.models.outbox import OutboxMessage

__all__ = [
    "Base",
    "Flight",
    "FlightReservation",
    "InboxMessage",
    "OutboxMessage",
    "ReservationPassenger",
]
