"""Focused unit tests for pure helpers in app.py without starting Streamlit."""
import ast
import unittest
from pathlib import Path
from typing import Any


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
SOURCE = APP_PATH.read_text(encoding="utf-8")
TREE = ast.parse(SOURCE, filename=str(APP_PATH))
TARGETS = {
    "normalize_chat_title",
    "deduplicate_models",
    "validate_cloud_chat_data",
    "format_provider_error",
    "validate_personal_memory",
    "validate_knowledge_documents",
    "validate_project_instructions",
    "extract_auth_cookie_value",
    "extract_document_text",
    "retrieve_knowledge_context",
    "format_web_sources",
    "image_data_url",
    "validate_full_backup",
    "recommend_model",
    "analyze_csv_data",
    "speech_player_html",
    "build_all_chat_backup",
}
FUNCTIONS = [
    node for node in TREE.body
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    and node.name in TARGETS
]
if {node.name for node in FUNCTIONS} != TARGETS:
    raise RuntimeError("A tested helper is missing from app.py")

NAMESPACE = {"Any": Any}
exec(compile(ast.Module(body=FUNCTIONS, type_ignores=[]), str(APP_PATH), "exec"), NAMESPACE)
normalize_chat_title = NAMESPACE["normalize_chat_title"]
deduplicate_models = NAMESPACE["deduplicate_models"]
validate_cloud_chat_data = NAMESPACE["validate_cloud_chat_data"]
format_provider_error = NAMESPACE["format_provider_error"]
validate_personal_memory = NAMESPACE["validate_personal_memory"]
validate_knowledge_documents = NAMESPACE["validate_knowledge_documents"]
validate_project_instructions = NAMESPACE["validate_project_instructions"]
extract_auth_cookie_value = NAMESPACE["extract_auth_cookie_value"]
extract_document_text = NAMESPACE["extract_document_text"]
retrieve_knowledge_context = NAMESPACE["retrieve_knowledge_context"]
format_web_sources = NAMESPACE["format_web_sources"]
image_data_url = NAMESPACE["image_data_url"]
analyze_csv_data = NAMESPACE["analyze_csv_data"]
recommend_model = NAMESPACE["recommend_model"]
validate_full_backup = NAMESPACE["validate_full_backup"]
speech_player_html = NAMESPACE["speech_player_html"]
build_all_chat_backup = NAMESPACE["build_all_chat_backup"]


def valid_data():
    return {
        "provider_conversations": {
            "OpenRouter": [{
                "id": "chat-1",
                "title": "Test",
                "messages": [{"role": "user", "content": "Halo"}],
            }]
        },
        "active_conversations": {"OpenRouter": "chat-1"},
    }


class MemoryAndKnowledgeTests(unittest.TestCase):
    def test_auth_cookie_prefers_live_browser_cookie(self):
        self.assertEqual(
            extract_auth_cookie_value(
                {"myukoosai_remember": "browser-token"},
                {"myukoosai_remember": "request-token"},
                "myukoosai_remember",
            ),
            "browser-token",
        )

    def test_auth_cookie_falls_back_to_initial_request(self):
        self.assertEqual(
            extract_auth_cookie_value(
                {}, {"myukoosai_remember": "request-token"}, "myukoosai_remember"
            ),
            "request-token",
        )

    def test_auth_cookie_ignores_invalid_values(self):
        self.assertIsNone(
            extract_auth_cookie_value(
                {"myukoosai_remember": None},
                {"myukoosai_remember": 42},
                "myukoosai_remember",
            )
        )

    def test_project_instructions_normalize_names_and_text(self):
        self.assertEqual(
            validate_project_instructions({"  Project A  ": "  Fokus pada Python  "}),
            {"Project A": "Fokus pada Python"},
        )

    def test_project_instructions_reject_oversized_or_invalid_entries(self):
        with self.assertRaises(ValueError):
            validate_project_instructions({"Project": "x" * 4001})
        with self.assertRaises(ValueError):
            validate_project_instructions({"": "instruksi"})

    def test_memory_normalizes_and_deduplicates(self):
        self.assertEqual(
            validate_personal_memory(["  suka   bahasa Indonesia ", "suka bahasa Indonesia"]),
            ["suka bahasa Indonesia"],
        )

    def test_memory_rejects_oversized_note(self):
        with self.assertRaises(ValueError):
            validate_personal_memory(["x" * 501])

    def test_knowledge_documents_rejects_total_over_limit(self):
        with self.assertRaises(ValueError):
            validate_knowledge_documents([
                {"id": "a", "name": "a.txt", "content": "x" * 100000}
                for _ in range(6)
            ])

    def test_extracts_utf8_text(self):
        self.assertEqual(extract_document_text("notes.txt", b"  Halo dunia  "), "Halo dunia")

    def test_rejects_unsupported_document(self):
        with self.assertRaises(ValueError):
            extract_document_text("file.exe", b"data")

    def test_retrieves_relevant_document_passage(self):
        docs = [{"id": "1", "name": "catatan.md", "content": "Kucing adalah hewan mamalia.\n\nMobil memakai bahan bakar."}]
        result = retrieve_knowledge_context(docs, "informasi tentang kucing")
        self.assertIn("Kucing adalah hewan mamalia", result)
        self.assertNotIn("Mobil memakai bahan bakar", result)



class MediaInputTests(unittest.TestCase):
    def test_encodes_valid_png_as_data_url(self):
        import base64
        encoded = image_data_url("sample.png", "image/png", b"png-bytes")
        self.assertTrue(encoded.startswith("data:image/png;base64,"))
        self.assertEqual(base64.b64decode(encoded.split(",", 1)[1]), b"png-bytes")

    def test_rejects_mismatched_image_type(self):
        with self.assertRaises(ValueError):
            image_data_url("sample.jpg", "image/png", b"bytes")

    def test_rejects_oversized_image(self):
        with self.assertRaises(ValueError):
            image_data_url("sample.png", "image/png", b"x" * (5 * 1024 * 1024 + 1))


class WebSearchTests(unittest.TestCase):
    def test_formats_numbered_sources_and_urls(self):
        formatted = format_web_sources([{
            "title": "Dokumentasi Python",
            "url": "https://docs.python.org/",
            "snippet": "Panduan resmi Python",
        }])
        self.assertIn("[1] Dokumentasi Python", formatted)
        self.assertIn("https://docs.python.org/", formatted)
        self.assertIn("Panduan resmi Python", formatted)


class ProviderErrorTests(unittest.TestCase):
    class FakeError(Exception):
        def __init__(self, status_code=None):
            super().__init__("private provider detail")
            self.status_code = status_code

    def test_maps_authentication_failure(self):
        self.assertIn("API key", format_provider_error(self.FakeError(401)))

    def test_maps_rate_limit(self):
        self.assertIn("kuota", format_provider_error(self.FakeError(429)))

    def test_maps_server_failure(self):
        self.assertIn("Server provider", format_provider_error(self.FakeError(503)))

    def test_does_not_echo_raw_exception_details(self):
        result = format_provider_error(self.FakeError(500))
        self.assertNotIn("private provider detail", result)


class ChatTitleTests(unittest.TestCase):
    def test_collapses_whitespace(self):
        self.assertEqual(normalize_chat_title("  Halo     dunia  "), "Halo dunia")

    def test_empty_title_uses_fallback(self):
        self.assertEqual(normalize_chat_title("  "), "Percakapan")
        self.assertEqual(normalize_chat_title("", "Chat baru"), "Chat baru")

    def test_title_is_limited_to_sixty_characters(self):
        self.assertEqual(len(normalize_chat_title("x" * 100)), 60)


class ModelCatalogTests(unittest.TestCase):
    def test_deduplicates_and_preserves_first_entry(self):
        models = deduplicate_models([
            {"id": " model-a ", "name": " First "},
            {"id": "model-a", "name": "Second"},
            {"id": "model-b", "name": ""},
        ])
        self.assertEqual([item["id"] for item in models], ["model-a", "model-b"])
        self.assertEqual(models[0]["name"], "First")
        self.assertEqual(models[1]["name"], "model-b")

    def test_skips_invalid_entries(self):
        self.assertEqual(
            deduplicate_models([None, {}, {"id": " "}, {"id": 42}]),
            [],
        )


class CloudValidationTests(unittest.TestCase):
    def assert_invalid(self, data):
        with self.assertRaises(ValueError):
            validate_cloud_chat_data(data)

    def test_accepts_valid_data(self):
        self.assertEqual(validate_cloud_chat_data(valid_data()), valid_data())

    def test_rejects_non_dictionary(self):
        self.assert_invalid([])

    def test_rejects_duplicate_chat_ids(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"].append({
            "id": "chat-1", "title": "Duplikat", "messages": [],
        })
        self.assert_invalid(data)

    def test_rejects_unknown_active_chat(self):
        data = valid_data()
        data["active_conversations"]["OpenRouter"] = "missing"
        self.assert_invalid(data)

    def test_rejects_invalid_message_role(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"][0]["messages"][0]["role"] = "system"
        self.assert_invalid(data)

    def test_rejects_oversized_message(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"][0]["messages"][0]["content"] = "x" * 100001
        self.assert_invalid(data)

    def test_rejects_more_than_two_thousand_messages_per_chat(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"][0]["messages"] = [
            {"role": "user", "content": "x"}
        ] * 2001
        self.assert_invalid(data)

    def test_rejects_oversized_system_prompt(self):
        data = valid_data()
        data["system_prompt"] = "x" * 12001
        self.assert_invalid(data)

    def test_rejects_too_many_custom_prompts(self):
        data = valid_data()
        data["custom_prompts"] = {f"template-{i}": "Isi" for i in range(51)}
        self.assert_invalid(data)

    def test_rejects_invalid_temperature(self):
        data = valid_data()
        data["temperature"] = 2.1
        self.assert_invalid(data)

    def test_rejects_invalid_pinned_flag(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"][0]["pinned"] = "false"
        self.assert_invalid(data)

    def test_rejects_title_longer_than_sixty_characters(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"][0]["title"] = "x" * 61
        self.assert_invalid(data)

    def test_rejects_more_than_five_hundred_chats_per_provider(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"] = [
            {"id": f"chat-{i}", "title": "Chat", "messages": []}
            for i in range(501)
        ]
        self.assert_invalid(data)

    def test_rejects_invalid_max_tokens(self):
        data = valid_data()
        data["max_tokens"] = 1000
        self.assert_invalid(data)

    def test_rejects_invalid_context_window(self):
        data = valid_data()
        data["context_window"] = 7
        self.assert_invalid(data)

    def test_accepts_supported_answer_settings(self):
        data = valid_data()
        data["max_tokens"] = 4096
        data["context_window"] = 20
        self.assertEqual(validate_cloud_chat_data(data), data)

    def test_rejects_boolean_temperature(self):
        data = valid_data()
        data["temperature"] = True
        self.assert_invalid(data)

    def test_rejects_context_window_over_sixty(self):
        data = valid_data()
        data["context_window"] = 64
        self.assert_invalid(data)

    def test_rejects_oversized_custom_prompt_body(self):
        data = valid_data()
        data["custom_prompts"] = {"Template": "x" * 4001}
        self.assert_invalid(data)

    def test_rejects_favorites_over_limit(self):
        data = valid_data()
        data["favorite_models"] = {"OpenRouter": [f"model-{i}" for i in range(501)]}
        self.assert_invalid(data)

    def test_rejects_model_preference_over_limit(self):
        data = valid_data()
        data["model_preferences"] = {"OpenRouter": "x" * 201}
        self.assert_invalid(data)

    def test_rejects_non_list_conversations(self):
        data = valid_data()
        data["provider_conversations"]["OpenRouter"] = {}
        self.assert_invalid(data)


class SpeechAndBackupTests(unittest.TestCase):
    def test_speech_player_escapes_script_breakout_text(self):
        html = NAMESPACE["speech_player_html"]("</script><script>alert(1)</script>")
        self.assertNotIn("</script><script>alert(1)", html)
        self.assertIn("\\u003c/script\\u003e", html)

    def test_full_backup_keeps_all_providers_and_active_chat(self):
        backup = NAMESPACE["build_all_chat_backup"](
            {"OpenRouter": [{"id": "a", "title": "Halo", "messages": [{"role": "user", "content": "Hai"}]}],
             "Bangunweb.com": []},
            {"OpenRouter": "a"},
        )
        self.assertEqual(backup["version"], 2)
        self.assertEqual(set(backup["provider_conversations"]), {"OpenRouter", "Bangunweb.com"})
        self.assertEqual(backup["active_conversations"], {"OpenRouter": "a"})

    def test_full_backup_rejects_unknown_active_chat(self):
        with self.assertRaises(ValueError):
            NAMESPACE["build_all_chat_backup"]({"OpenRouter": []}, {"OpenRouter": "missing"})


class WorkspaceUpgradeTests(unittest.TestCase):
    def test_csv_preview_and_numeric_summary(self):
        result = analyze_csv_data(b"nama,nilai\nA,10\nB,20\n")
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["numeric"]["nilai"]["mean"], 15)

    def test_csv_rejects_oversized_input_and_too_many_columns(self):
        with self.assertRaises(ValueError):
            analyze_csv_data(b"x" * (2 * 1024 * 1024 + 1))
        with self.assertRaises(ValueError):
            analyze_csv_data((",".join(f"c{i}" for i in range(51)) + "\n").encode())

    def test_router_suggests_code_model_without_unknown_model(self):
        catalog = [{"id": "general-free", "name": "General"}, {"id": "deepseek-coder", "name": "Coder"}]
        self.assertEqual(recommend_model("Tolong debug kode Python", catalog, "general-free"), "deepseek-coder")

    def test_full_backup_validation_rejects_unknown_active_chat(self):
        with self.assertRaises(ValueError):
            validate_full_backup({"version": 2, "provider_conversations": {"OpenRouter": []},
                                  "active_conversations": {"OpenRouter": "missing"}})


if __name__ == "__main__":
    unittest.main()
