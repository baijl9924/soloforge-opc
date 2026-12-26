"""Stdlib REST API + static frontend server (`python -m soloforge serve`)."""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .cashflow import CashflowStore, simulate_cashflow_runway
from .contract_audit import audit_contract, load_redlines
from .quoting import parse_and_quote, quote_to_csv, quote_to_markdown
from .workflow_bench import load_presets, run_benchmark_suite, run_three_agent_pipeline

DEFAULT_DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


class SoloForgeServer(ThreadingHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        handler_cls: type[BaseHTTPRequestHandler],
        docs_dir: Path | None = None,
        db_path: str | Path = ":memory:",
    ) -> None:
        super().__init__(server_address, handler_cls)
        self.docs_dir = (docs_dir or DEFAULT_DOCS_DIR).resolve()
        self.db_path = str(db_path)
        self._init_store()

    def _init_store(self) -> None:
        store = CashflowStore(self.db_path)
        try:
            ledger = store.export_ledger()
            if not ledger["receivables"]:
                store.seed_from_default()
        finally:
            store.close()


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.end_headers()
    handler.wfile.write(body)


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0") or 0)
    if length <= 0:
        return {}
    if length > 1_000_000:
        raise ValueError("Payload too large (>1MB)")
    raw = handler.rfile.read(length).decode("utf-8")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("JSON body must be an object")
    return parsed


class SoloForgeHandler(BaseHTTPRequestHandler):
    server: SoloForgeServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            return _json_response(self, HTTPStatus.OK, {"status": "ok", "service": "soloforge-opc", "mode": "offline-deterministic"})
        if path == "/api/presets":
            return _json_response(self, HTTPStatus.OK, load_presets())
        if path == "/api/redlines":
            return _json_response(self, HTTPStatus.OK, load_redlines())
        if path == "/api/benchmark":
            return _json_response(self, HTTPStatus.OK, run_benchmark_suite())
        if path == "/api/ledger":
            store = CashflowStore(self.server.db_path)
            try:
                return _json_response(self, HTTPStatus.OK, store.export_ledger())
            finally:
                store.close()
        if path == "/api/runs":
            store = CashflowStore(self.server.db_path)
            try:
                return _json_response(self, HTTPStatus.OK, {"runs": store.list_agent_runs()})
            finally:
                store.close()

        # Serve static docs/ assets with strict path traversal guard
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        candidate = (self.server.docs_dir / rel).resolve()
        if not str(candidate).startswith(str(self.server.docs_dir)) or not candidate.is_file():
            return _json_response(self, HTTPStatus.NOT_FOUND, {"error": "Not found"})
        ctype, _ = mimetypes.guess_type(str(candidate))
        data = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8" if (ctype or "").startswith("text/") or ctype in ("application/javascript", "application/json") else (ctype or "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            body = _read_json_body(self)
        except (ValueError, json.JSONDecodeError) as exc:
            return _json_response(self, HTTPStatus.BAD_REQUEST, {"error": str(exc)})

        try:
            if path == "/api/quote":
                quote = parse_and_quote(
                    str(body.get("rfp_text", "")),
                    day_rate=float(body.get("day_rate", 1500)),
                    direct_cost=float(body.get("direct_cost", 2000)),
                    use_llm=bool(body.get("use_llm", False)),
                )
                if body.get("format") == "markdown":
                    return _json_response(self, HTTPStatus.OK, {"markdown": quote_to_markdown(quote)})
                if body.get("format") == "csv":
                    return _json_response(self, HTTPStatus.OK, {"csv": quote_to_csv(quote)})
                return _json_response(self, HTTPStatus.OK, quote)

            if path == "/api/audit":
                audit = audit_contract(
                    str(body.get("contract_text", "")),
                    total_rmb=float(body.get("total_rmb", 40000)),
                    use_llm=bool(body.get("use_llm", False)),
                )
                return _json_response(self, HTTPStatus.OK, audit)

            if path == "/api/cashflow/simulate":
                ledger = body.get("ledger")
                if not isinstance(ledger, dict):
                    store = CashflowStore(self.server.db_path)
                    try:
                        ledger = store.export_ledger()
                    finally:
                        store.close()
                result = simulate_cashflow_runway(
                    ledger=ledger,
                    horizon_days=int(body.get("horizon_days", 90)),
                    simulations=min(1000, max(50, int(body.get("simulations", 400)))),
                    delay_days=int(body.get("delay_days", 0)),
                    delay_target=str(body.get("delay_target", "largest")),
                    expense_shock_pct=float(body.get("expense_shock_pct", 0.0)),
                    seed=int(body.get("seed", 20270110)),
                )
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/api/pipeline":
                store = CashflowStore(self.server.db_path)
                try:
                    result = run_three_agent_pipeline(
                        case_name=str(body.get("case_name", "未命名项目")),
                        rfp_text=str(body.get("rfp_text", "")),
                        contract_text=str(body.get("contract_text", "")),
                        day_rate=float(body.get("day_rate", 1500)),
                        direct_cost=float(body.get("direct_cost", 2000)),
                        store=store,
                        use_llm=bool(body.get("use_llm", False)),
                    )
                    return _json_response(self, HTTPStatus.OK, result)
                finally:
                    store.close()

            return _json_response(self, HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except Exception as exc:  # noqa: BLE001
            return _json_response(self, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})


def serve(host: str = "127.0.0.1", port: int = 8787, db_path: str | Path = "soloforge_local.db") -> None:
    server = SoloForgeServer((host, port), SoloForgeHandler, db_path=db_path)
    print(f"SoloForge OPC workbench serving on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
