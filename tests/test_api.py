"""Tests for the standalone FastAPI backend and web shell."""
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import (
    FRONTEND_DIR, app, health_check, verify_supabase_access_token, web_home
)

client = TestClient(app)


class ApiTests(unittest.TestCase):
    def tearDown(self):
        app.dependency_overrides.clear()

    def authenticated(self):
        app.dependency_overrides[verify_supabase_access_token] = lambda: {"id": "verified-user"}

    def test_health_endpoint_payload(self):
        self.assertEqual(health_check(), {
            "status": "ok", "service": "myukoosai-api", "version": app.version
        })

    def test_health_route_is_registered(self):
        self.assertIn("/api/health", {route.path for route in app.routes})

    def test_frontend_homepage_is_served_from_expected_file(self):
        response = web_home()
        self.assertEqual(Path(response.path), FRONTEND_DIR / "index.html")
        self.assertTrue(Path(response.path).is_file())

    def test_frontend_assets_exist(self):
        for asset in ("web.css", "web.js"):
            with self.subTest(asset=asset):
                self.assertTrue((FRONTEND_DIR / asset).is_file())

    def test_security_headers_are_added(self):
        response = client.get("/api/health")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])

    def test_chat_rejects_missing_session(self):
        response = client.post("/api/chat", json={
            "messages": [{"role": "user", "content": "Halo"}]
        })
        self.assertEqual(response.status_code, 401)

    def test_chat_uses_verified_identity(self):
        self.authenticated()
        with patch("api.main.create_ai_reply", return_value={
            "role": "assistant", "content": "Hai!"
        }):
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "Halo"}]},
                headers={"Authorization": "Bearer verified-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user_id"], "verified-user")
        self.assertEqual(response.json()["message"]["content"], "Hai!")

    def test_chat_rejects_oversized_message(self):
        response = client.post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "x" * 12001}]},
            headers={"Authorization": "Bearer test"},
        )
        self.assertEqual(response.status_code, 422)

    def test_conversation_list_uses_user_token(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{"id": "abc", "title": "Test"}]) as rest:
            response = client.get(
                "/api/conversations",
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["title"], "Test")
        self.assertEqual(rest.call_args.args[:3], ("GET", "myukoosai_web_conversations", "user-token"))

    def test_conversation_save_is_scoped_to_verified_user(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{"id": "saved-id"}]) as rest:
            response = client.post(
                "/api/conversations",
                json={"title": "Test", "messages": [{"role": "user", "content": "Halo"}]},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(rest.call_args.kwargs["payload"]["user_id"], "verified-user")

    def test_knowledge_upload_rejects_oversized_document(self):
        self.authenticated()
        response = client.post(
            "/api/knowledge",
            json={"title": "Huge", "content": "x" * 20001},
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(response.status_code, 422)

    def test_knowledge_upload_uses_verified_identity(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{"id": "doc-id", "title": "Notes"}]) as rest:
            response = client.post(
                "/api/knowledge",
                json={"title": "Notes", "content": "Catatan pribadi"},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(rest.call_args.kwargs["payload"]["user_id"], "verified-user")


if __name__ == "__main__":
    unittest.main()
