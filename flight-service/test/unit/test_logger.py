import io
import json
import logging
import unittest

from app.infrastructure.logger import ECSFormatter, log


class LoggerTest(unittest.TestCase):
    def setUp(self):
        self.output = io.StringIO()
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(ECSFormatter("flight-service", "0.1.0", "test"))

        logger = logging.getLogger("app")
        previous = logger.handlers, logger.level, logger.propagate
        logger.handlers, logger.propagate = [handler], False
        logger.setLevel(logging.DEBUG)

        def restore():
            logger.handlers, logger.propagate = previous[0], previous[2]
            logger.setLevel(previous[1])

        self.addCleanup(restore)

    def written(self):
        entry = json.loads(self.output.getvalue())
        self.output.seek(0)
        self.output.truncate()
        return entry

    def test_fields(self):
        cases = [
            ("request id", log.with_request_id("abc"), {"http.request.id": "abc"}),
            (
                "http request",
                log.with_http_request("GET", "/flights", "10.0.0.1"),
                {"http.request.method": "GET", "url.path": "/flights", "client.ip": "10.0.0.1"},
            ),
            (
                "error",
                log.with_error(ValueError("boom"), error_code="E1"),
                {"error.type": "ValueError", "error.message": "boom", "error.code": "E1"},
            ),
            (
                "chained event",
                log.with_event("flight-create", "success").with_field("flight.seats", 2),
                {"event.action": "flight-create", "event.outcome": "success", "flight.seats": 2},
            ),
        ]
        for name, logger, expected in cases:
            with self.subTest(name):
                logger.warn("something")
                entry = self.written()

                self.assertRegex(entry.pop("@timestamp"), r"^\d{4}-\d\d-\d\dT[\d:]{8}\.\d{3}Z$")
                self.assertEqual(
                    entry,
                    {
                        "log.level": "WARN",
                        "message": "something",
                        "service.name": "flight-service",
                        "service.version": "0.1.0",
                        "labels": {"environment": "test"},
                        **expected,
                    },
                )

    def test_with_does_not_change_the_parent(self):
        log.with_field("flight.id", "1")
        log.info("something")

        self.assertNotIn("flight.id", self.written())
