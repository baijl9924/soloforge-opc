"""Unit tests for Module C (cashflow.py)."""

from __future__ import annotations

from pathlib import Path

from soloforge.cashflow import CashflowStore, compute_aging_buckets, simulate_cashflow_runway


def test_sqlite_ledger_persistence_and_mark_paid(tmp_path: Path) -> None:
    db = tmp_path / "opc.db"
    store = CashflowStore(db)
    store.seed_from_default()
    store.add_receivable("REC-999", "测试客户", "二期款", 15000, "2027-02-01")
    store.mark_paid("REC-101")
    store.close()

    reopened = CashflowStore(db)
    ledger = reopened.export_ledger()
    reopened.close()
    ids = {r["id"]: r["status"] for r in ledger["receivables"]}
    assert ids["REC-999"] == "pending"
    assert ids["REC-101"] == "paid"


def test_aging_buckets_classify_all_tiers() -> None:
    recs = [
        {"id": "A", "amount": 1000, "due_date": "2027-01-15", "status": "pending", "risk": "low"},
        {"id": "B", "amount": 2000, "due_date": "2026-12-20", "status": "overdue", "risk": "low"},
        {"id": "C", "amount": 3000, "due_date": "2026-11-20", "status": "overdue", "risk": "medium"},
        {"id": "D", "amount": 4000, "due_date": "2026-10-01", "status": "overdue", "risk": "high"},
        {"id": "E", "amount": 9000, "due_date": "2026-09-01", "status": "paid", "risk": "low"},
    ]
    aging = compute_aging_buckets(recs, as_of="2027-01-01")
    assert aging["buckets"]["current"]["amount"] == 1000.0
    assert aging["buckets"]["d0_30"]["amount"] == 2000.0
    assert aging["buckets"]["d31_60"]["amount"] == 3000.0
    assert aging["buckets"]["d60_plus"]["amount"] == 4000.0
    assert aging["total_receivables"] == 10000.0
    assert aging["overdue_receivables"] == 9000.0


def test_monte_carlo_determinism_and_stress_dominance() -> None:
    store = CashflowStore(":memory:")
    store.seed_from_default()
    ledger = store.export_ledger()
    store.close()

    base1 = simulate_cashflow_runway(ledger, delay_days=0, simulations=200, seed=42)
    base2 = simulate_cashflow_runway(ledger, delay_days=0, simulations=200, seed=42)
    assert base1["p10_curve"] == base2["p10_curve"]
    assert base1["p50_curve"] == base2["p50_curve"]

    stressed = simulate_cashflow_runway(
        ledger,
        delay_days=45,
        delay_target="top2",
        expense_shock_pct=0.25,
        simulations=200,
        seed=42,
    )
    assert stressed["min_p10_balance"] < base1["min_p10_balance"]
    assert stressed["end_p50_balance"] <= base1["end_p50_balance"]
    assert len(stressed["p50_curve"]) == 91
