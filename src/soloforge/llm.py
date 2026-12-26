"""Optional OpenAI/Qwen/DeepSeek-compatible HTTP adapter using Python stdlib only."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LLMConfig:
    api_base: str
    api_key: str
    model: str
    timeout_s: float = 20.0

    @property
    def enabled(self) -> bool:
        return bool(self.api_base and self.api_key and self.model)


def load_llm_config() -> LLMConfig:
    """Read optional LLM settings from environment variables."""
    api_base = os.environ.get("SOLOFORGE_API_BASE", "").strip().rstrip("/")
    api_key = os.environ.get("SOLOFORGE_API_KEY", "").strip()
    model = os.environ.get("SOLOFORGE_MODEL", "").strip()
    timeout_raw = os.environ.get("SOLOFORGE_TIMEOUT_S", "20").strip()
    try:
        timeout_s = max(2.0, min(60.0, float(timeout_raw)))
    except ValueError:
        timeout_s = 20.0
    return LLMConfig(api_base=api_base, api_key=api_key, model=model, timeout_s=timeout_s)


def call_chat_completion(
    system_prompt: str,
    user_prompt: str,
    config: LLMConfig | None = None,
) -> dict[str, Any]:
    """Call an OpenAI-compatible chat/completions endpoint.

    Returns a dict with keys: ok, mode, content, error, model.
    Never raises on network or config absence; callers can seamlessly fall back
    to the deterministic offline engine.
    """
    cfg = config or load_llm_config()
    if not cfg.enabled:
        return {
            "ok": False,
            "mode": "offline-deterministic",
            "content": None,
            "error": "No LLM credentials configured (SOLOFORGE_API_BASE/KEY/MODEL).",
            "model": None,
        }

    endpoint = (
        cfg.api_base
        if cfg.api_base.endswith("/chat/completions")
        else f"{cfg.api_base}/chat/completions"
    )
    payload = {
        "model": cfg.model,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg.api_key}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=cfg.timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        return {
            "ok": True,
            "mode": "llm-enhanced",
            "content": content,
            "error": None,
            "model": cfg.model,
        }
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as exc:
        return {
            "ok": False,
            "mode": "offline-deterministic",
            "content": None,
            "error": f"LLM fallback triggered: {exc}",
            "model": cfg.model,
        }
