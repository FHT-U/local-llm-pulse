"""Core checks. Standard library only; no API key is required or stored."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Callable

Opener = Callable[..., Any]


@dataclass
class CheckResult:
    name: str
    ok: bool
    latency_ms: float
    detail: str
    data: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _request_json(
    url: str,
    *,
    timeout: float,
    payload: dict[str, Any] | None = None,
    opener: Opener = urllib.request.urlopen,
) -> tuple[dict[str, Any], float]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers)
    started = time.perf_counter()
    with opener(request, timeout=timeout) as response:
        raw = response.read()
    latency_ms = (time.perf_counter() - started) * 1000
    return json.loads(raw.decode("utf-8")), latency_ms


def _base_url(base_url: str) -> str:
    return base_url.rstrip("/")


def check_models(
    base_url: str, *, timeout: float = 5.0, opener: Opener = urllib.request.urlopen
) -> CheckResult:
    """Check GET /v1/models and return the advertised model ids."""
    url = f"{_base_url(base_url)}/v1/models"
    try:
        payload, latency = _request_json(url, timeout=timeout, opener=opener)
        models = [item.get("id") for item in payload.get("data", []) if item.get("id")]
        return CheckResult(
            name="models",
            ok=bool(models),
            latency_ms=round(latency, 1),
            detail=f"{len(models)} model(s) advertised" if models else "no models advertised",
            data={"models": models},
        )
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return CheckResult("models", False, 0.0, f"{type(exc).__name__}: {exc}")


def check_chat(
    base_url: str,
    model: str,
    *,
    timeout: float = 30.0,
    opener: Opener = urllib.request.urlopen,
) -> CheckResult:
    """Send a tiny chat completion and verify a non-empty answer."""
    url = f"{_base_url(base_url)}/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
        "max_tokens": 8,
        "temperature": 0,
    }
    try:
        data, latency = _request_json(url, timeout=timeout, payload=payload, opener=opener)
        choices = data.get("choices") or []
        content = ""
        if choices:
            content = ((choices[0].get("message") or {}).get("content") or "").strip()
        return CheckResult(
            name="chat",
            ok=bool(content),
            latency_ms=round(latency, 1),
            detail=f"reply: {content[:80]!r}" if content else "empty reply",
            data={"model": data.get("model", model)},
        )
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return CheckResult("chat", False, 0.0, f"{type(exc).__name__}: {exc}")


def run_checks(
    base_url: str,
    *,
    model: str | None = None,
    timeout: float = 5.0,
    chat: bool = False,
    opener: Opener = urllib.request.urlopen,
) -> list[CheckResult]:
    results = [check_models(base_url, timeout=timeout, opener=opener)]
    if chat:
        chosen = model
        if chosen is None and results[0].data:
            models = results[0].data.get("models") or []
            chosen = models[0] if models else None
        if chosen:
            results.append(
                check_chat(base_url, chosen, timeout=max(timeout, 30.0), opener=opener)
            )
        else:
            results.append(CheckResult("chat", False, 0.0, "no model available to test"))
    return results
