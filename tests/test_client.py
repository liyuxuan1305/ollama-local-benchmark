import unittest
import urllib.error
from unittest.mock import patch

from ollama_bench.client import OllamaClient, OllamaError


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


class ClientTests(unittest.TestCase):
    @patch("urllib.request.urlopen")
    def test_list_models(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse(b'{"models":[{"name":"qwen:test"}]}')
        models = OllamaClient().list_models()
        self.assertEqual(models[0]["name"], "qwen:test")

    @patch("urllib.request.urlopen")
    def test_invalid_json_raises_helpful_error(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse(b"not-json")
        with self.assertRaisesRegex(OllamaError, "invalid JSON"):
            OllamaClient().list_models()

    @patch("urllib.request.urlopen")
    def test_http_error_includes_server_response(self, mocked_urlopen):
        mocked_urlopen.side_effect = urllib.error.HTTPError(
            "http://localhost:11434/api/tags", 500, "server error", {}, None
        )
        with self.assertRaisesRegex(OllamaError, "HTTP 500"):
            OllamaClient().list_models()

    @patch("urllib.request.urlopen")
    def test_malformed_model_entry_is_rejected(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse(b'{"models":[null]}')
        with self.assertRaisesRegex(OllamaError, "model entry"):
            OllamaClient().list_models()

    def test_nonpositive_timeout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timeout"):
            OllamaClient(timeout=0)


if __name__ == "__main__":
    unittest.main()
