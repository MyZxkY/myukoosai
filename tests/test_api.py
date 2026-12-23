"""Tests for the standalone FastAPI backend."""
import unittest

from api.main import app, health_check


class ApiHealthTests(unittest.TestCase):
    def test_health_endpoint_payload(self):
        self.assertEqual(
            health_check(),
            {"status": "ok", "service": "myukoosai-api", "version": app.version},
        )

    def test_health_route_is_registered(self):
        routes = {route.path for route in app.routes}
        self.assertIn("/api/health", routes)


if __name__ == "__main__":
    unittest.main()
