import unittest
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError

from app.core.service.flight_service import (
    DuplicateFlightError,
    InvalidFlightError,
    create_flight,
    reserve_flight,
)
from app.models import Flight, FlightReservation, OutboxMessage

DEPARTURE = datetime(2027, 1, 10, 8, 0, tzinfo=UTC)


class FakeSession:
    def __init__(self, *, flight=None, reservation=None, redelivery=False, flush_error=None):
        self.flight = flight
        self.reservation = reservation
        self.redelivery = redelivery
        self.flush_error = flush_error
        self.added = []
        self.lock_requested = False

    def scalar(self, statement):
        if statement.is_insert:
            return None if self.redelivery else uuid4()
        return self.reservation

    def get(self, model, ident, *, with_for_update=False, populate_existing=False):
        self.lock_requested = with_for_update
        return self.flight if self.flight and self.flight.id == ident else None

    def add(self, instance):
        self.added.append(instance)

    def flush(self):
        if self.flush_error:
            raise self.flush_error
        for instance in self.added:
            instance.id = instance.id or uuid4()

    def added_of(self, model):
        return [instance for instance in self.added if isinstance(instance, model)]


def flight_data(**overrides):
    data = {
        "flight_number": "TB1234",
        "airline": "TripBox Air",
        "origin": "GRU",
        "destination": "REC",
        "departure_at": DEPARTURE,
        "arrival_at": DEPARTURE + timedelta(hours=3),
        "total_seats": 180,
        "price_cents": 45990,
    }
    return data | overrides


class CreateFlightTest(unittest.TestCase):
    def test_creates_with_every_seat_available(self):
        db = FakeSession()

        flight = create_flight(db, **flight_data(origin="gru", destination="rec"))

        self.assertEqual(db.added, [flight])
        self.assertEqual((flight.origin, flight.destination), ("GRU", "REC"))
        self.assertEqual(flight.available_seats, 180)
        self.assertEqual(flight.currency, "BRL")

    def test_rejects_invalid_input(self):
        naive = DEPARTURE.replace(tzinfo=None)
        cases = [
            ("short origin", {"origin": "GR"}, "IATA"),
            ("numeric destination", {"destination": "R3C"}, "IATA"),
            ("same airports", {"destination": "gru"}, "must differ"),
            ("naive departure", {"departure_at": naive}, "timezone"),
            ("naive arrival", {"arrival_at": naive}, "timezone"),
            ("arrival equals departure", {"arrival_at": DEPARTURE}, "after departure_at"),
            ("no seats", {"total_seats": 0}, "total_seats"),
            ("free flight", {"price_cents": 0}, "price_cents"),
        ]
        for name, overrides, message in cases:
            with self.subTest(name):
                db = FakeSession()
                with self.assertRaisesRegex(InvalidFlightError, message):
                    create_flight(db, **flight_data(**overrides))
                self.assertEqual(db.added, [])

    def test_translates_integrity_errors(self):
        cases = [
            ("unique violation", UniqueViolation(), DuplicateFlightError),
            ("other violation", ForeignKeyViolation(), IntegrityError),
        ]
        for name, original, expected in cases:
            with self.subTest(name):
                db = FakeSession(flush_error=IntegrityError("INSERT", {}, original))
                with self.assertRaises(expected):
                    create_flight(db, **flight_data())


class ReserveFlightTest(unittest.TestCase):
    def setUp(self):
        self.booking_id = uuid4()
        self.message_id = uuid4()

    def make_flight(self, available=10):
        return Flight(id=uuid4(), available_seats=available, price_cents=1000, currency="BRL")

    def reserve(self, db, *, flight_id, seats=2, traceparent=None):
        return reserve_flight(
            db,
            message_id=self.message_id,
            booking_id=self.booking_id,
            flight_id=flight_id,
            seats=seats,
            topic="flight.commands",
            partition=0,
            offset=1,
            traceparent=traceparent,
        )

    def test_new_reservation(self):
        cases = [
            # name, available, seats, status, event, failure, seats left
            ("enough seats", 10, 2, "RESERVED", "FlightReserved", None, 8),
            ("last seats", 2, 2, "RESERVED", "FlightReserved", None, 0),
            ("not enough seats", 1, 2, "REJECTED", "FlightReservationRejected",
             "not enough seats", 1),
        ]
        for name, available, seats, status, event, failure, left in cases:
            with self.subTest(name):
                flight = self.make_flight(available)
                db = FakeSession(flight=flight)

                reply = self.reserve(db, flight_id=flight.id, seats=seats)

                [reservation] = db.added_of(FlightReservation)
                self.assertTrue(db.lock_requested)
                self.assertEqual(flight.available_seats, left)
                self.assertEqual(reservation.status, status)
                self.assertEqual(reservation.amount_cents, 1000 * seats)
                self.assertEqual(reply.event_type, event)
                self.assertEqual(reply.aggregate_id, reservation.id)
                self.assertEqual(reply.message_key, str(self.booking_id))
                self.assertEqual(reply.payload["reservation_id"], str(reservation.id))
                self.assertEqual(reply.payload.get("failure_reason"), failure)

    def test_rejects_without_a_reservation_row(self):
        flight = self.make_flight()
        cases = [
            ("unknown flight", uuid4(), 2, "flight not found"),
            ("zero seats", flight.id, 0, "seats must be positive"),
            ("negative seats", flight.id, -1, "seats must be positive"),
        ]
        for name, flight_id, seats, failure in cases:
            with self.subTest(name):
                db = FakeSession(flight=flight)

                reply = self.reserve(db, flight_id=flight_id, seats=seats)

                self.assertEqual(db.added_of(FlightReservation), [])
                self.assertEqual(flight.available_seats, 10)
                self.assertEqual(reply.event_type, "FlightReservationRejected")
                self.assertEqual(reply.aggregate_id, self.booking_id)
                self.assertEqual(reply.payload["failure_reason"], failure)

    def test_replies_with_the_existing_reservation_state(self):
        cases = [
            ("RESERVED", "FlightReserved"),
            ("REJECTED", "FlightReservationRejected"),
            ("CANCELLED", "FlightCancelled"),
        ]
        for status, event in cases:
            with self.subTest(status):
                flight = self.make_flight()
                existing = FlightReservation(
                    id=uuid4(),
                    booking_id=self.booking_id,
                    flight_id=flight.id,
                    seats=3,
                    amount_cents=3000,
                    currency="BRL",
                    status=status,
                )
                db = FakeSession(flight=flight, reservation=existing)

                reply = self.reserve(db, flight_id=flight.id, seats=5)

                self.assertEqual(flight.available_seats, 10)
                self.assertEqual(db.added, [reply])
                self.assertEqual(reply.event_type, event)
                self.assertEqual(reply.payload["seats"], 3)

    def test_logs_the_outcome(self):
        flight = self.make_flight()
        cases = [
            # name, session, seats, level, message, outcome
            ("reserved", FakeSession(flight=flight), 2, "INFO", "flight reserved", "success"),
            ("rejected", FakeSession(flight=flight), 99, "WARNING",
             "flight reservation rejected", "failure"),
            ("redelivery", FakeSession(redelivery=True), 2, "INFO",
             "redelivered message ignored", None),
        ]
        for name, db, seats, level, message, outcome in cases:
            with self.subTest(name), self.assertLogs("app") as logs:
                self.reserve(db, flight_id=flight.id, seats=seats)

                [record] = logs.records
                self.assertEqual((record.levelname, record.getMessage()), (level, message))
                self.assertEqual(record.fields.get("event.outcome"), outcome)
                self.assertEqual(record.fields["booking.id"], self.booking_id)

    def test_redelivery_does_nothing(self):
        flight = self.make_flight()
        db = FakeSession(flight=flight, redelivery=True)

        self.assertIsNone(self.reserve(db, flight_id=flight.id))
        self.assertEqual(db.added, [])
        self.assertEqual(flight.available_seats, 10)

    def test_reply_headers(self):
        base = {
            "correlation_id": str(self.booking_id),
            "causation_id": str(self.message_id),
        }
        cases = [
            ("without trace", None, base),
            ("with trace", "00-abc-def-01", base | {"traceparent": "00-abc-def-01"}),
        ]
        for name, traceparent, headers in cases:
            with self.subTest(name):
                db = FakeSession()

                self.reserve(db, flight_id=uuid4(), traceparent=traceparent)

                [reply] = db.added_of(OutboxMessage)
                self.assertEqual(reply.headers, headers)


if __name__ == "__main__":
    unittest.main()
