import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select

from test.integration.database import DatabaseTestCase, SessionLocal, create_database

from app.core.service.flight_service import DuplicateFlightError, create_flight, reserve_flight
from app.models import Flight, FlightReservation, InboxMessage, OutboxMessage

DEPARTURE = datetime(2027, 1, 10, 8, 0, tzinfo=timezone.utc)


def setUpModule():
    create_database()


class FlightReservationTest(DatabaseTestCase):
    def create_flight(self, total_seats=10):
        with SessionLocal() as db:
            flight = create_flight(
                db,
                flight_number="TB1234",
                airline="TripBox Air",
                origin="GRU",
                destination="REC",
                departure_at=DEPARTURE,
                arrival_at=DEPARTURE + timedelta(hours=3),
                total_seats=total_seats,
                price_cents=1000,
            )
            db.commit()
            return flight.id

    def reserve(self, flight_id, *, message_id=None, booking_id=None, seats=2):
        with SessionLocal() as db:
            reply = reserve_flight(
                db,
                message_id=message_id or uuid4(),
                booking_id=booking_id or uuid4(),
                flight_id=flight_id,
                seats=seats,
                topic="flight.commands",
                partition=0,
                offset=1,
            )
            db.commit()
            return reply and reply.event_type

    def available_seats(self, flight_id):
        with SessionLocal() as db:
            return db.get(Flight, flight_id).available_seats

    def count(self, model):
        with SessionLocal() as db:
            return db.scalar(select(func.count()).select_from(model))

    def test_duplicate_flight(self):
        self.create_flight()

        with self.assertRaises(DuplicateFlightError):
            self.create_flight()
        self.assertEqual(self.count(Flight), 1)

    def test_reservation_is_persisted_with_inbox_and_reply(self):
        flight_id = self.create_flight()

        self.assertEqual(self.reserve(flight_id), "FlightReserved")

        self.assertEqual(self.available_seats(flight_id), 8)
        for model in (FlightReservation, InboxMessage, OutboxMessage):
            self.assertEqual(self.count(model), 1, model.__name__)
        with SessionLocal() as db:
            reply = db.scalars(select(OutboxMessage)).one()
            self.assertEqual((reply.status, reply.topic), ("PENDING", "flight.replies"))
            self.assertEqual(reply.payload["amount_cents"], 2000)

    def test_unknown_flight_only_writes_inbox_and_reply(self):
        self.assertEqual(self.reserve(uuid4()), "FlightReservationRejected")

        self.assertEqual(self.count(FlightReservation), 0)
        self.assertEqual(self.count(InboxMessage), 1)
        self.assertEqual(self.count(OutboxMessage), 1)

    def test_repeated_commands_take_seats_once(self):
        message_id, booking_id = uuid4(), uuid4()
        cases = [
            # name, message_id, reply, inbox rows, outbox rows
            ("first delivery", message_id, "FlightReserved", 1, 1),
            ("redelivery", message_id, None, 1, 1),
            ("same booking, new message", uuid4(), "FlightReserved", 2, 2),
        ]
        flight_id = self.create_flight()
        for name, message, event, inbox, outbox in cases:
            with self.subTest(name):
                reply = self.reserve(flight_id, message_id=message, booking_id=booking_id)

                self.assertEqual(reply, event)
                self.assertEqual(self.available_seats(flight_id), 8)
                self.assertEqual(self.count(InboxMessage), inbox)
                self.assertEqual(self.count(OutboxMessage), outbox)

    def test_rollback_leaves_no_trace(self):
        flight_id = self.create_flight()

        with SessionLocal() as db:
            reserve_flight(
                db,
                message_id=uuid4(),
                booking_id=uuid4(),
                flight_id=flight_id,
                seats=2,
                topic="flight.commands",
                partition=0,
                offset=1,
            )
            db.rollback()

        self.assertEqual(self.available_seats(flight_id), 10)
        for model in (FlightReservation, InboxMessage, OutboxMessage):
            self.assertEqual(self.count(model), 0, model.__name__)

    def test_concurrent_reservations_do_not_oversell(self):
        flight_id = self.create_flight(total_seats=5)

        with ThreadPoolExecutor(max_workers=10) as pool:
            replies = list(pool.map(lambda _: self.reserve(flight_id, seats=1), range(20)))

        self.assertEqual(replies.count("FlightReserved"), 5)
        self.assertEqual(replies.count("FlightReservationRejected"), 15)
        self.assertEqual(self.available_seats(flight_id), 0)


if __name__ == "__main__":
    unittest.main()
