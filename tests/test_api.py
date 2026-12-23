"""Tests for the standalone FastAPI backend and web shell."""
import unittest
from pathlib import Path

from api.main import FRONTEND_DIR, app, health_check, web_home


class ApiHealthTests(unittest.TestCase):
    def test_health_endpoint_payload(self):
        self.assertEqual(
            health_check(),
            {"status": "ok", "service": "myukoosai-api", "version": app.version},
        )

    def test_health_route_is_registered(self):
        routes = {route.path for route in app.routes}
        self.assertIn("/api/health", routes)

    def test_frontend_homepage_is_served_from_expected_file(self):
        response = web_home()
        self.assertEqual(Path(response.path), FRONTEND_DIR / "index.html")
        self.assertTrue(Path(response.path).is_file())

    def test_frontend_assets_exist(self):
        for asset in ("web.css", "web.js"):
            with self.subTest(asset=asset):
                self.assertTrue((FRONTEND_DIR / asset).is_file())

    def test_security_middleware_is_registered(self):
        middleware_names = {item.cls.__name__ for item in app.user_middleware}
        self.assertIn("BaseHTTPMiddleware", middleware_names)


if __name__ == "__main__":
    unittest.main()
