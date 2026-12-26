"""Unit tests for Module A (quoting.py)."""

from __future__ import annotations

import math

from soloforge.quoting import (
    compute_tax_breakdown,
    parse_and_quote,
    quote_to_csv,
    quote_to_markdown,
)
from soloforge.workflow_bench import load_presets


def test_pert_math_and_monotonic_tiers() -> None:
    sc = load_presets()["scenarios"][0]
    q = parse_and_quote(sc["rfp_zh"], day_rate=sc["day_rate"], direct_cost=sc["direct_cost"])

    assert len(q["deliverables"]) >= 4
    expected_sum = round(sum(d["expected"] for d in q["deliverables"]), 2)
    var_sum = sum(d["variance"] for d in q["deliverables"])
    assert math.isclose(q["pert"]["expected_days"], expected_sum, abs_tol=0.05)
    assert math.isclose(q["pert"]["sd_days"], math.sqrt(var_sum), abs_tol=0.05)
    assert q["pert"]["p50_days"] < q["pert"]["p85_days"] < q["pert"]["p95_days"]

    basic, std, flagship = q["tiers"]
    assert basic["gross_rmb"] < std["gross_rmb"] < flagship["gross_rmb"]


def test_scope_trap_detection_and_buffer_cap() -> None:
    noisy_rfp = (
        "免费帮我们清洗历史 500 份扫描 PDF，顺便再看情况加个工单模块，"
        "上线后长期免费维护，先不给样机，赶黑五下个月必须上线，还要免费送个裂变分销功能。"
    )
    q = parse_and_quote(noisy_rfp, day_rate=1500, direct_cost=1000)
    ids = {t["id"] for t in q["scope_traps"]}
    assert {"T01", "T02", "T03", "T04", "T05", "T06"}.issubset(ids)
    assert q["trap_buffer_pct"] == 35  # capped at 35%


def test_short_rfp_fallback_adds_core_item() -> None:
    q = parse_and_quote("简单做个工具", day_rate=1200, direct_cost=0)
    assert [d["id"] for d in q["deliverables"]] == ["D01", "D99"]


def test_china_tax_comparison_ordering() -> None:
    rows = compute_tax_breakdown(gross_rmb=50000, direct_cost=4000)
    assert [r["id"] for r in rows] == ["sole_1pct", "small_3pct", "general_6pct"]
    # Higher VAT rate reduces ex-VAT revenue and net take-home for same gross price
    assert rows[0]["take_home_rmb"] > rows[1]["take_home_rmb"] > rows[2]["take_home_rmb"]
    assert math.isclose(rows[2]["net_of_vat_rmb"], 50000 / 1.06, abs_tol=0.05)


def test_markdown_and_csv_exporters() -> None:
    sc = load_presets()["scenarios"][1]
    q = parse_and_quote(sc["rfp_zh"], day_rate=sc["day_rate"], direct_cost=sc["direct_cost"])
    md = quote_to_markdown(q)
    csv_text = quote_to_csv(q)
    assert "PERT 三点工期拆解" in md
    assert "三档含税报价方案" in md
    assert "Deliverable_ZH" in csv_text
    assert "D01" in csv_text
