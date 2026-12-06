"""Minimal Ollama HTTP API client using only the Python standard library."""

from __future__ import annotations

import json
import math
import urllib.error
import urllib.request
from typing import Any


class OllamaError(RuntimeError):
    """Raised when Ollama cannot be reached or returns an invalid response."""


class OllamaClient:
    def __init__(self, host: str = "http://127.0.0.1:11434", timeout: float = 300.0):
        if not isinstance(host, str) or not host.strip():
            raise ValueError("host must be a non-empty URL")
        if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a finite number greater than 0")
        self.host = host.strip().rstrip("/")
        self.timeout = timeout

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.host}{path}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        method = "GET" if payload is None else "POST"
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise OllamaError(f"Ollama returned HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise OllamaError(f"Could not reach Ollama at {url}: {reason}") from exc
        try:
            raw = body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise OllamaError(f"Ollama returned non-UTF-8 data from {path}") from exc
        try:
            result = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise OllamaError(f"Ollama returned invalid JSON from {path}") from exc
        if not isinstance(result, dict):
            raise OllamaError(f"Ollama returned an unexpected response from {path}")
        return result

    def list_models(self) -> list[dict[str, Any]]:
        result = self._request("/api/tags")
        models = result.get("models", [])
        if not isinstance(models, list):
            raise OllamaError("Unexpected /api/tags response: 'models' is not a list")
        if any(not isinstance(item, dict) for item in models):
            raise OllamaError("Unexpected /api/tags response: a model entry is not an object")
        return models

    def generate(self, model: str, prompt: str, num_predict: int = 128) -> dict[str, Any]:
        result = self._request(
            "/api/generate",
            {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0, "num_predict": num_predict},
            },
        )
        if result.get("error"):
            raise OllamaError(str(result["error"]))
        return result
