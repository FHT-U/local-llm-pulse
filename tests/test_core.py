import io
import json
import unittest

from local_llm_pulse.core import check_chat, check_models, run_checks


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def opener_for(payload):
    def opener(request, timeout=None):
        return FakeResponse(json.dumps(payload).encode("utf-8"))

    return opener


class ModelsCheckTest(unittest.TestCase):
    def test_lists_models(self):
        result = check_models(
            "http://127.0.0.1:8080/",
            opener=opener_for({"data": [{"id": "qwen"}, {"id": "llama"}]}),
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.data["models"], ["qwen", "llama"])

    def test_empty_models_fails(self):
        result = check_models("http://x", opener=opener_for({"data": []}))
        self.assertFalse(result.ok)

    def test_connection_error_is_reported_not_raised(self):
        def boom(request, timeout=None):
            raise OSError("connection refused")

        result = check_models("http://x", opener=boom)
        self.assertFalse(result.ok)
        self.assertIn("connection refused", result.detail)


class ChatCheckTest(unittest.TestCase):
    def test_ok_reply(self):
        payload = {"model": "qwen",
                   "choices": [{"message": {"content": "OK"}}]}
        result = check_chat("http://x", "qwen", opener=opener_for(payload))
        self.assertTrue(result.ok)
        self.assertIn("OK", result.detail)

    def test_empty_reply_fails(self):
        payload = {"choices": [{"message": {"content": "  "}}]}
        result = check_chat("http://x", "qwen", opener=opener_for(payload))
        self.assertFalse(result.ok)


class RunChecksTest(unittest.TestCase):
    def test_chat_uses_first_advertised_model(self):
        seen = []

        def opener(request, timeout=None):
            seen.append(request.full_url)
            if request.full_url.endswith("/v1/models"):
                payload = {"data": [{"id": "first-model"}]}
            else:
                payload = {"choices": [{"message": {"content": "OK"}}]}
            return FakeResponse(json.dumps(payload).encode("utf-8"))

        results = run_checks("http://x", chat=True, opener=opener)
        self.assertEqual([r.ok for r in results], [True, True])
        self.assertTrue(seen[1].endswith("/v1/chat/completions"))


if __name__ == "__main__":
    unittest.main()
