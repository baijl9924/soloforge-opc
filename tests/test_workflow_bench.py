"""Unit tests for Module D (workflow_bench.py)."""

from __future__ import annotations

from soloforge.cashflow import CashflowStore
from soloforge.workflow_bench import load_presets, run_benchmark_suite, run_three_agent_pipeline


def test_pipeline_verdicts_and_sqlite_audit_log() -> None:
    scenarios = {s["id"]: s for s in load_presets()["scenarios"]}
    store = CashflowStore(":memory:")
    store.seed_from_default()

    risky = scenarios["rag-enterprise"]
    r1 = run_three_agent_pipeline(risky["name_zh"], risky["rfp_zh"], risky["contract_zh"], risky["day_rate"], risky["direct_cost"], store=store)
    assert r1["verdict"] == "REDLINE_REQUIRED"
    assert len(r1["agents"]) == 3

    clean = scenarios["iot-algo"]
    r2 = run_three_agent_pipeline(clean["name_zh"], clean["rfp_zh"], clean["contract_zh"], clean["day_rate"], clean["direct_cost"], store=store)
    assert r2["verdict"] == "GO"

    runs = store.list_agent_runs()
    store.close()
    assert len(runs) == 2
    assert runs[0]["verdict"] == "GO"
    assert runs[1]["verdict"] == "REDLINE_REQUIRED"


def test_12_case_benchmark_perfect_regression_accuracy() -> None:
    report = run_benchmark_suite()
    assert report["case_count"] == 12
    assert report["total_planted_redlines"] == 44
    assert report["redline_recall_pct"] == 100.0
    assert report["redline_precision_pct"] == 100.0
    assert report["avg_auto_ms"] > 0
    assert report["throughput_multiplier_est"] > 1.0
