"""Exact parity test between Python backend (src/soloforge) and JS mirror (docs/engine.js)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from soloforge.cashflow import CashflowStore, simulate_cashflow_runway
from soloforge.contract_audit import audit_contract, load_redlines
from soloforge.quoting import parse_and_quote
from soloforge.workflow_bench import load_presets

ROOT = Path(__file__).resolve().parents[1]
ENGINE_JS = ROOT / "docs" / "engine.js"


def _run_node(payload: dict) -> dict:
    script = f"""
const engine = require({json.dumps(str(ENGINE_JS))});
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = {{
  quotes: input.scenarios.map(s => engine.parseAndQuote(s.rfp_zh, s.day_rate, s.direct_cost)),
  audits: input.scenarios.map(s => engine.auditContract(s.contract_zh, input.redlines, 40000)),
  cf_base: engine.simulateCashflowRunway(input.ledger, {{ horizon_days: 90, simulations: 120, delay_days: 0, seed: 20270110 }}),
  cf_stress: engine.simulateCashflowRunway(input.ledger, {{ horizon_days: 90, simulations: 120, delay_days: 30, delay_target: 'largest', seed: 20270110 }})
}};
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(
        ["node", "-e", script],
        input=json.dumps(payload, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def test_js_engine_matches_python_exact_parity() -> None:
    presets = load_presets()
    redlines = load_redlines()
    store = CashflowStore(":memory:")
    store.seed_from_default()
    ledger = store.export_ledger()
    store.close()

    js = _run_node({"scenarios": presets["scenarios"], "redlines": redlines, "ledger": ledger})

    for idx, sc in enumerate(presets["scenarios"]):
        py_q = parse_and_quote(sc["rfp_zh"], day_rate=sc["day_rate"], direct_cost=sc["direct_cost"])
        js_q = js["quotes"][idx]
        assert [d["id"] for d in py_q["deliverables"]] == [d["id"] for d in js_q["deliverables"]]
        assert [t["id"] for t in py_q["scope_traps"]] == [t["id"] for t in js_q["scope_traps"]]
        assert py_q["pert"] == js_q["pert"]
        assert [t["gross_rmb"] for t in py_q["tiers"]] == [t["gross_rmb"] for t in js_q["tiers"]]
        assert py_q["tiers"][1]["tax_comparison"] == js_q["tiers"][1]["tax_comparison"]

        py_a = audit_contract(sc["contract_zh"], total_rmb=40000)
        js_a = js["audits"][idx]
        assert py_a["risk_score"] == js_a["risk_score"]
        assert py_a["risk_level"] == js_a["risk_level"]
        assert [f["id"] for f in py_a["findings"]] == [f["id"] for f in js_a["findings"]]

    # Exact bit-for-bit Monte Carlo parity via identical Mulberry32 PRNG!
    py_base = simulate_cashflow_runway(ledger, horizon_days=90, simulations=120, delay_days=0, seed=20270110)
    py_stress = simulate_cashflow_runway(ledger, horizon_days=90, simulations=120, delay_days=30, delay_target="largest", seed=20270110)
    assert py_base["p10_curve"] == js["cf_base"]["p10_curve"]
    assert py_base["p50_curve"] == js["cf_base"]["p50_curve"]
    assert py_base["p90_curve"] == js["cf_base"]["p90_curve"]
    assert py_stress["p10_curve"] == js["cf_stress"]["p10_curve"]
    assert py_stress["min_p10_balance"] == js["cf_stress"]["min_p10_balance"]
