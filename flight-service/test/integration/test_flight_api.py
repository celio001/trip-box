import json
import socket
import threading
import time
import unittest
from datetime import datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import uvicorn

from app.main import app
from app.models import Flight
from test.integration.database import DatabaseTestCase, SessionLocal, create_database

PAYLOAD = {
    "flight_number": "TB1234",
    "airline": "TripBox Air",
    "origin": "gru",
    "destination": "rec",
    "departure_at": "2027-01-10T08:00:00-03:00",
    "arrival_at": "2027-01-10T11:10:00-03:00",
    "total_seats": 180,
    "price_cents": 45990,
}


def setUpModule():
    create_database()

    # a real server on a free port, so no HTTP test client dependency is needed
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()

    def stop():
        server.should_exit = True
        thread.join(timeout=5)
        listener.close()

    unittest.addModuleCleanup(stop)

    deadline = time.monotonic() + 5
    while not server.started:
        if time.monotonic() > deadline or not thread.is_alive():
            raise RuntimeError("test server did not start")
        time.sleep(0.01)

    global URL
    URL = f"http://127.0.0.1:{listener.getsockname()[1]}/api/v1/flights"


def post(payload):
    request = Request(
        URL, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)


class CreateFlightApiTest(DatabaseTestCase):
    def count_flights(self):
        with SessionLocal() as db:
            return db.query(Flight).count()

    def test_creates_flight(self):
        status, body = post(PAYLOAD)

        self.assertEqual(status, 201, body)
        self.assertEqual((body["origin"], body["destination"]), ("GRU", "REC"))
        self.assertEqual(body["available_seats"], 180)
        self.assertEqual(body["currency"], "BRL")
        self.assertEqual(
            datetime.fromisoformat(body["departure_at"]),
            datetime.fromisoformat(PAYLOAD["departure_at"]),
        )
        self.assertEqual(self.count_flights(), 1)

    def test_duplicate_returns_conflict(self):
        post(PAYLOAD)

        status, body = post(PAYLOAD)

        self.assertEqual(status, 409, body)
        self.assertIn("flight already exists", body["detail"])
        self.assertEqual(self.count_flights(), 1)

    def test_logs_the_outcome(self):
        cases = [
            ("created", PAYLOAD, "flight created", None),
            ("duplicate", PAYLOAD, "flight already exists", "DUPLICATE_FLIGHT"),
            ("invalid", PAYLOAD | {"destination": "GRU"}, "invalid flight", "INVALID_FLIGHT"),
        ]
        for name, payload, message, code in cases:
            with self.subTest(name), self.assertLogs("app") as logs:
                post(payload)

                [record] = logs.records
                self.assertEqual(record.getMessage(), message)
                self.assertEqual(record.fields.get("error.code"), code)

    def test_rejects_bad_requests(self):
        cases = [
            ("same airports", {"destination": "GRU"}, 400),
            ("arrival before departure", {"arrival_at": "2027-01-10T07:00:00-03:00"}, 400),
            ("naive datetime", {"departure_at": "2027-01-10T08:00:00"}, 400),
            ("invalid IATA", {"origin": "G1U"}, 422),
            ("flight number too long", {"flight_number": "X" * 11}, 422),
            ("no seats", {"total_seats": 0}, 422),
            ("seats overflow", {"total_seats": 2**31}, 422),
            ("lowercase currency", {"currency": "brl"}, 422),
        ]
        for name, overrides, expected in cases:
            with self.subTest(name):
                status, body = post(PAYLOAD | overrides)

                self.assertEqual(status, expected, body)
        self.assertEqual(self.count_flights(), 0)


if __name__ == "__main__":
    unittest.main()
