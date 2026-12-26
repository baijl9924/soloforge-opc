"""Integration tests for REST API server and optional LLM adapter fallback."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from soloforge.llm import LLMConfig, call_chat_completion
from soloforge.server import SoloForgeHandler, SoloForgeServer


def _req(base: str, path: str, payload: dict | None = None) -> tuple[int, str]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8")


def test_rest_api_endpoints_and_traversal_guard() -> None:
    server = SoloForgeServer(("127.0.0.1", 0), SoloForgeHandler, db_path=":memory:")
    host, port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://{host}:{port}"
    try:
        st, body = _req(base, "/api/health")
        assert st == 200 and json.loads(body)["status"] == "ok"

        st, body = _req(base, "/api/quote", {"rfp_text": "RAG 知识库 PDF 解析 + Docker 部署", "day_rate": 1600, "direct_cost": 2000})
        assert st == 200
        q = json.loads(body)
        assert len(q["tiers"]) == 3

        st, body = _req(base, "/api/quote", {"rfp_text": "小程序预约", "format": "markdown"})
        assert st == 200 and "PERT" in json.loads(body)["markdown"]

        st, body = _req(base, "/api/audit", {"contract_text": "无限连带责任，永久免费维护。", "total_rmb": 30000})
        assert st == 200 and json.loads(body)["risk_level"] == "high"

        st, body = _req(base, "/api/cashflow/simulate", {"delay_days": 30, "simulations": 100})
        assert st == 200 and len(json.loads(body)["p50_curve"]) == 91

        st, body = _req(base, "/api/pipeline", {"case_name": "API测试", "rfp_text": "Docker 部署", "contract_text": "零首付"})
        assert st == 200 and json.loads(body)["verdict"] == "NEGOTIATE"

        st, html = _req(base, "/")
        assert st == 200 and "独行工坊 SoloForge" in html

        # Path traversal must fail closed
        st, _ = _req(base, "/../pyproject.toml")
        assert st == 404
    finally:
        server.shutdown()
        server.server_close()


def test_llm_adapter_falls_back_cleanly_without_credentials() -> None:
    cfg = LLMConfig(api_base="", api_key="", model="")
    resp = call_chat_completion("sys", "user", config=cfg)
    assert resp["ok"] is False
    assert resp["mode"] == "offline-deterministic"
