"""Tests for the standalone FastAPI backend and web shell."""
import base64
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import (
    FRONTEND_DIR, app, health_check, safe_calculate, verify_supabase_access_token, web_home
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

    def test_public_config_exposes_only_publishable_key(self):
        response = client.get("/api/config")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["auth_ready"])
        self.assertTrue(response.json()["supabase_publishable_key"].startswith("sb_publishable_"))
        self.assertNotIn("service_role", response.json())

    def test_chat_rejects_missing_session(self):
        response = client.post("/api/chat", json={
            "messages": [{"role": "user", "content": "Halo"}]
        })
        self.assertEqual(response.status_code, 401)

    def test_chat_uses_verified_identity(self):
        self.authenticated()
        with patch("api.main.load_user_data", return_value=({}, True)), patch("api.main.create_ai_reply", return_value={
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
        self.authenticated()
        response = client.post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "x" * 12001}]},
            headers={"Authorization": "Bearer test"},
        )
        self.assertEqual(response.status_code, 422)

    def test_chat_uses_selected_knowledge_context(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{
            "title": "Catatan", "content": "Fakta khusus untuk konteks"
        }]) as rest, patch("api.main.load_user_data", return_value=({}, True)), patch("api.main.create_ai_reply", return_value={
            "role": "assistant", "content": "Jawaban"
        }) as ai:
            response = client.post(
                "/api/chat",
                json={
                    "messages": [{"role": "user", "content": "Jelaskan"}],
                    "knowledge_ids": ["11111111-1111-4111-8111-111111111111"],
                },
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Fakta khusus untuk konteks", ai.call_args.args[0][0].content)
        self.assertTrue(any(call.args[1] == "myukoosai_web_knowledge" for call in rest.call_args_list))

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
        self.assertEqual(rest.call_args.kwargs["params"]["user_id"], "eq.verified-user")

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
        self.assertEqual(rest.call_args.kwargs["payload"]["title"], "Test")

    def test_conversation_update_is_scoped_to_verified_user(self):
        self.authenticated()
        conversation_id = "11111111-1111-4111-8111-111111111111"
        with patch("api.main.supabase_rest", return_value=[{"id": conversation_id}]) as rest:
            response = client.post(
                "/api/conversations",
                json={"id": conversation_id, "title": "  Judul  ", "messages": [{"role": "user", "content": "Halo"}]},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(rest.call_args.kwargs["params"]["user_id"], "eq.verified-user")
        self.assertEqual(rest.call_args.kwargs["payload"]["title"], "Judul")

    def test_conversation_save_rejects_whitespace_title(self):
        self.authenticated()
        response = client.post(
            "/api/conversations",
            json={"title": "   ", "messages": [{"role": "user", "content": "Halo"}]},
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(response.status_code, 422)

    def test_knowledge_list_is_scoped_to_verified_user(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[]) as rest:
            response = client.get("/api/knowledge", headers={"Authorization": "Bearer user-token"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(rest.call_args.kwargs["params"]["user_id"], "eq.verified-user")

    def test_selected_knowledge_query_is_scoped_to_verified_user(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{"title": "Private", "content": "Only my data"}]) as rest, \\
             patch("api.main.load_user_data", return_value=({}, True)), \\
             patch("api.main.create_ai_reply", return_value={"role": "assistant", "content": "OK"}):
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "Summarize"}],
                      "plugins": ["knowledge_base"],
                      "knowledge_ids": ["11111111-1111-4111-8111-111111111111"]},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        knowledge_calls = [call for call in rest.call_args_list if call.args[1] == "myukoosai_web_knowledge"]
        self.assertEqual(knowledge_calls[0].kwargs["params"]["user_id"], "eq.verified-user")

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


    def test_conversation_rename_uses_verified_user_scope(self):
        self.authenticated()
        conversation_id = "11111111-1111-4111-8111-111111111111"
        with patch("api.main.supabase_rest", return_value=[{"id": conversation_id, "title": "Judul baru"}]) as rest:
            response = client.patch(
                f"/api/conversations/{conversation_id}",
                json={"title": "Judul baru"},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(rest.call_args.args[:3], ("PATCH", "myukoosai_web_conversations", "user-token"))
        self.assertEqual(rest.call_args.kwargs["params"]["user_id"], "eq.verified-user")
        self.assertEqual(rest.call_args.kwargs["payload"]["title"], "Judul baru")

    def test_conversation_rename_rejects_blank_title(self):
        self.authenticated()
        response = client.patch(
            "/api/conversations/11111111-1111-4111-8111-111111111111",
            json={"title": "   "},
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(response.status_code, 422)

    def test_preferences_read_uses_authenticated_user_token(self):
        self.authenticated()
        with patch("api.main.supabase_rest", return_value=[{"data": {"personal_memory": ["Belajar Python"], "temperature": 0.4, "secret_other": "hidden"}}]) as rest:
            response = client.get("/api/preferences", headers={"Authorization": "Bearer user-token"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["personal_memory"], ["Belajar Python"])
        self.assertNotIn("secret_other", response.text)
        self.assertEqual(rest.call_args.args[:3], ("GET", "myukoosai_user_data", "user-token"))

    def test_preferences_update_preserves_unrelated_user_data(self):
        self.authenticated()
        with patch("api.main.load_user_data", return_value=({"favorite_models": ["model-x"]}, True)), patch("api.main.supabase_rest", return_value=[{"user_id": "verified-user"}]) as save:
            response = client.put("/api/preferences", json={"personal_memory": ["Membangun aplikasi"], "temperature": 0.5}, headers={"Authorization": "Bearer user-token"})
        self.assertEqual(response.status_code, 200)
        stored = save.call_args.kwargs["payload"]["data"]
        self.assertEqual(stored["favorite_models"], ["model-x"])
        self.assertEqual(stored["personal_memory"], ["Membangun aplikasi"])

    def test_preferences_reject_long_memory_items(self):
        self.authenticated()
        response = client.put("/api/preferences", json={"personal_memory": ["x" * 501]}, headers={"Authorization": "Bearer user-token"})
        self.assertEqual(response.status_code, 422)

    def test_provider_catalog_does_not_expose_credentials(self):
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "server-secret", "AI_MODEL": "openrouter/free"}):
            response = client.get("/api/providers")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["providers"][0]["configured"])
        self.assertNotIn("server-secret", response.text)

    def test_chat_accepts_provider_model_and_generation_settings(self):
        self.authenticated()
        with patch("api.main.load_user_data", return_value=({}, True)), patch("api.main.create_ai_reply", return_value={"role": "assistant", "content": "Hai"}) as ai:
            response = client.post(
                "/api/chat",
                json={
                    "messages": [{"role": "user", "content": "Halo"}],
                    "provider": "bangunweb", "model": "bw-swift",
                    "temperature": 0.3, "max_tokens": 512,
                    "system_prompt": "Jawab ringkas",
                },
                headers={"Authorization": "Bearer verified-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["provider"], "bangunweb")
        self.assertEqual(ai.call_args.kwargs["provider"], "bangunweb")
        self.assertEqual(ai.call_args.kwargs["model"], "bw-swift")
        self.assertEqual(ai.call_args.kwargs["max_tokens"], 512)

    def test_chat_rejects_invalid_generation_settings(self):
        self.authenticated()
        response = client.post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "Halo"}], "temperature": 3},
            headers={"Authorization": "Bearer verified-token"},
        )
        self.assertEqual(response.status_code, 422)

    def test_knowledge_upload_extracts_text_file(self):
        self.authenticated()
        encoded = base64.b64encode(b"Dokumen percobaan").decode("ascii")
        with patch("api.main.supabase_rest", return_value=[{"id": "doc-1", "title": "catatan.txt"}]) as save:
            response = client.post(
                "/api/knowledge",
                json={"title": "catatan.txt", "filename": "catatan.txt", "content_base64": encoded},
                headers={"Authorization": "Bearer verified-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(save.call_args.kwargs["payload"]["content"], "Dokumen percobaan")

    def test_knowledge_upload_rejects_unsupported_extension(self):
        self.authenticated()
        encoded = base64.b64encode(b"binary").decode("ascii")
        response = client.post(
            "/api/knowledge",
            json={"title": "bad.exe", "filename": "bad.exe", "content_base64": encoded},
            headers={"Authorization": "Bearer verified-token"},
        )
        self.assertEqual(response.status_code, 415)

    def test_plugin_catalog_lists_only_implemented_plugins(self):
        response = client.get("/api/plugins")
        self.assertEqual(response.status_code, 200)
        plugin_ids = {item["id"] for item in response.json()["plugins"]}
        self.assertEqual(plugin_ids, {"web_search", "knowledge_base", "agent_mode", "calculator"})
        self.assertTrue(all(item["available"] for item in response.json()["plugins"]))

    def test_chat_runs_only_explicitly_selected_plugins(self):
        self.authenticated()
        with patch("api.main.load_user_data", return_value=({}, True)), \
             patch("api.main.search_web_context") as search, \
             patch("api.main.create_ai_reply", return_value={"role": "assistant", "content": "Jawaban"}) as ai:
            response = client.post(
                "/api/chat",
                json={
                    "messages": [{"role": "user", "content": "Halo"}],
                    "web_search": True,
                    "agent_mode": True,
                    "plugins": [],
                },
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        search.assert_not_called()
        self.assertEqual(ai.call_count, 1)

    def test_calculator_evaluates_basic_arithmetic_safely(self):
        self.assertEqual(safe_calculate("(12 + 8) * 3 / 2"), 30)
        self.assertEqual(safe_calculate("2 ** 8"), 256)

    def test_calculator_rejects_code_and_unsafe_expressions(self):
        for expression in ("__import__('os').system('whoami')", "2 ** 1000", "True + 1"):
            with self.subTest(expression=expression):
                with self.assertRaises((ValueError, SyntaxError)):
                    safe_calculate(expression)

    def test_chat_injects_calculator_result_only_when_selected(self):
        self.authenticated()
        with patch("api.main.load_user_data", return_value=({}, True)), patch(
            "api.main.create_ai_reply", return_value={"role": "assistant", "content": "Hasilnya 42"}
        ) as ai:
            response = client.post(
                "/api/chat",
                json={"messages": [{"role": "user", "content": "hitung 6 * 7"}], "plugins": ["calculator"]},
                headers={"Authorization": "Bearer user-token"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any("42" in item.content for item in ai.call_args.args[0] if item.role == "system"))

    def test_chat_rejects_unknown_plugin_id(self):
        self.authenticated()
        response = client.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "Halo"}],
                "plugins": ["shell_access"],
            },
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(response.status_code, 422)

if __name__ == "__main__":
    unittest.main()
