"""Module D: 3-agent OPC pipeline orchestrator & reproducible 12-case efficiency benchmark."""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from typing import Any

from .cashflow import CashflowStore, simulate_cashflow_runway
from .contract_audit import audit_contract
from .quoting import parse_and_quote

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_presets() -> dict[str, Any]:
    with (DATA_DIR / "presets.json").open("r", encoding="utf-8") as fh:
        return json.load(fh)


def run_three_agent_pipeline(
    case_name: str,
    rfp_text: str,
    contract_text: str,
    day_rate: float = 1500.0,
    direct_cost: float = 2000.0,
    store: CashflowStore | None = None,
    use_llm: bool = False,
) -> dict[str, Any]:
    """Coordinate 3 role agents: Commercial Quoter -> Legal Auditor -> Finance Officer."""
    t0 = time.perf_counter()

    # Agent 1: 商务报价 Agent
    t_a1 = time.perf_counter()
    quote = parse_and_quote(rfp_text, day_rate=day_rate, direct_cost=direct_cost, use_llm=use_llm)
    std_tier = quote["tiers"][1]
    a1_ms = round((time.perf_counter() - t_a1) * 1000.0, 2)

    # Agent 2: 法务审校 Agent
    t_a2 = time.perf_counter()
    audit = audit_contract(contract_text, total_rmb=std_tier["gross_rmb"], use_llm=use_llm)
    a2_ms = round((time.perf_counter() - t_a2) * 1000.0, 2)

    # Agent 3: 财务交付 Agent
    t_a3 = time.perf_counter()
    owns_store = store is None
    active_store = store or CashflowStore(":memory:")
    if owns_store:
        active_store.seed_from_default()

    ledger = active_store.export_ledger()
    as_of = dt.date.fromisoformat(ledger["as_of"])
    # Project the proposed 30/40/30 milestones onto a copy of the ledger for stress testing
    projected_ledger = json.loads(json.dumps(ledger))
    offsets = [3, max(14, int(round(std_tier["days"] * 0.8))), max(28, int(round(std_tier["days"] * 1.4)))]
    for idx, ms in enumerate(audit["safe_milestones"]):
        projected_ledger["receivables"].append(
            {
                "id": f"PROP-{ms['stage']}",
                "client_zh": case_name,
                "client_en": case_name,
                "project_zh": ms["title_zh"],
                "project_en": ms["title_en"],
                "amount": ms["amount_rmb"],
                "due_date": (as_of + dt.timedelta(days=offsets[idx])).isoformat(),
                "status": "pending",
                "risk": "low" if idx == 0 else "medium",
            }
        )

    baseline_runway = simulate_cashflow_runway(projected_ledger, horizon_days=90, simulations=240, delay_days=0)
    stress_runway = simulate_cashflow_runway(projected_ledger, horizon_days=90, simulations=240, delay_days=30, delay_target="largest")
    a3_ms = round((time.perf_counter() - t_a3) * 1000.0, 2)

    if audit["risk_level"] == "high":
        verdict = "REDLINE_REQUIRED"
        verdict_zh = "拦截：必须先修订严重合同红线后再签约"
        verdict_en = "HOLD: Revise critical contract redlines before signing"
    elif audit["risk_level"] == "medium":
        verdict = "NEGOTIATE"
        verdict_zh = "谈判修订：存在高风险商业条款，建议补充替换文案后签约"
        verdict_en = "NEGOTIATE: Revise high-risk terms using suggested redlines before signing"
    elif stress_runway["zero_day_p10"] is not None:
        verdict = "CASHFLOW_CAUTION"
        verdict_zh = "预警：合同可控，但大客户延期 30 天将击穿现金零点，须提高首付比例"
        verdict_en = "CAUTION: Raise upfront deposit; 30-day delay breaches zero cash"
    else:
        verdict = "GO"
        verdict_zh = "放行：报价、合同条款与 90 天现金流压力测试均达标"
        verdict_en = "GO: Quote, contract redlines, and 90-day runway stress test passed"

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    result = {
        "case_name": case_name,
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "verdict_en": verdict_en,
        "elapsed_ms": total_ms,
        "agents": [
            {
                "role_zh": "商务报价 Agent",
                "role_en": "Commercial Quoter Agent",
                "elapsed_ms": a1_ms,
                "output_zh": f"识别 {len(quote['deliverables'])} 个模块、{len(quote['scope_traps'])} 个范围隐患；标准含税报价 ¥{std_tier['gross_rmb']:,.0f}（P85 {std_tier['days']} 人天）",
                "output_en": f"{len(quote['deliverables'])} modules, {len(quote['scope_traps'])} traps; Standard quote RMB {std_tier['gross_rmb']:,.0f} (P85 {std_tier['days']}d)",
            },
            {
                "role_zh": "法务审校 Agent",
                "role_en": "Legal Auditor Agent",
                "elapsed_ms": a2_ms,
                "output_zh": f"扫描 14 类红线命中 {len(audit['findings'])} 项，风险评分 {audit['risk_score']}/100；已生成 30/40/30 安全里程碑",
                "output_en": f"Scanned 14 redlines, {len(audit['findings'])} flagged, risk {audit['risk_score']}/100; 30/40/30 milestones generated",
            },
            {
                "role_zh": "财务交付 Agent",
                "role_en": "Finance Runway Agent",
                "elapsed_ms": a3_ms,
                "output_zh": f"纳入新单压测（大客户+30天）：最低 P10 余额 ¥{stress_runway['min_p10_balance']:,.0f}，低于安全线概率 {round(stress_runway['prob_below_reserve'] * 100, 1)}%",
                "output_en": f"Stressed (+30d delay): min P10 RMB {stress_runway['min_p10_balance']:,.0f}, reserve breach prob {round(stress_runway['prob_below_reserve'] * 100, 1)}%",
            },
        ],
        "quote": quote,
        "audit": audit,
        "baseline_runway_summary": {
            "min_p10_balance": baseline_runway["min_p10_balance"],
            "crunch_day_p10": baseline_runway["crunch_day_p10"],
            "prob_below_reserve": baseline_runway["prob_below_reserve"],
        },
        "stress_runway_summary": {
            "min_p10_balance": stress_runway["min_p10_balance"],
            "crunch_day_p10": stress_runway["crunch_day_p10"],
            "zero_day_p10": stress_runway["zero_day_p10"],
            "prob_below_reserve": stress_runway["prob_below_reserve"],
        },
    }

    run_id = active_store.log_agent_run(
        case_name=case_name,
        quote_std_rmb=std_tier["gross_rmb"],
        risk_score=audit["risk_score"],
        verdict=verdict,
        payload={
            "elapsed_ms": total_ms,
            "redlines": [f["id"] for f in audit["findings"]],
            "traps": [t["id"] for t in quote["scope_traps"]],
        },
    )
    result["audit_log_id"] = run_id

    if owns_store:
        active_store.close()
    return result


def run_benchmark_suite(db_path: str | Path = ":memory:") -> dict[str, Any]:
    """Run the reproducible 12-case solo-OPC efficiency benchmark."""
    presets = load_presets()
    scenarios = {s["id"]: s for s in presets["scenarios"]}
    store = CashflowStore(db_path)
    store.seed_from_default()

    results: list[dict[str, Any]] = []
    total_planted = 0
    total_tp = 0
    total_fp = 0
    total_manual_min = 0.0
    total_auto_ms = 0.0
    total_traps = 0

    for case in presets["benchmark_cases"]:
        if "scenario_id" in case:
            sc = scenarios[case["scenario_id"]]
            rfp_text = sc["rfp_zh"]
            contract_text = sc["contract_zh"]
            day_rate = sc["day_rate"]
            direct_cost = sc["direct_cost"]
        else:
            rfp_text = case["rfp_zh"]
            contract_text = case["contract_zh"]
            day_rate = 1500.0
            direct_cost = 2000.0

        run = run_three_agent_pipeline(
            case_name=case["name_zh"],
            rfp_text=rfp_text,
            contract_text=contract_text,
            day_rate=day_rate,
            direct_cost=direct_cost,
            store=store,
        )
        detected = {f["id"] for f in run["audit"]["findings"]}
        planted = set(case["planted_redlines"])
        tp = len(detected & planted)
        fp = len(detected - planted)
        fn = len(planted - detected)

        total_planted += len(planted)
        total_tp += tp
        total_fp += fp
        total_manual_min += float(case["manual_min"])
        total_auto_ms += float(run["elapsed_ms"])
        total_traps += len(run["quote"]["scope_traps"])

        lead_warning = (
            (90 - run["stress_runway_summary"]["crunch_day_p10"])
            if run["stress_runway_summary"]["crunch_day_p10"] is not None
            else 90
        )

        results.append(
            {
                "id": case["id"],
                "name_zh": case["name_zh"],
                "name_en": case["name_en"],
                "manual_min_est": case["manual_min"],
                "auto_ms": run["elapsed_ms"],
                "std_quote_rmb": run["quote"]["tiers"][1]["gross_rmb"],
                "traps_caught": len(run["quote"]["scope_traps"]),
                "planted_redlines": sorted(planted),
                "detected_redlines": sorted(detected),
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "risk_score": run["audit"]["risk_score"],
                "verdict": run["verdict"],
                "lead_warning_days": lead_warning,
            }
        )

    store.close()
    recall = (total_tp / total_planted) if total_planted > 0 else 1.0
    precision = (total_tp / (total_tp + total_fp)) if (total_tp + total_fp) > 0 else 1.0
    avg_manual_min = round(total_manual_min / len(results), 1)
    avg_auto_ms = round(total_auto_ms / len(results), 2)
    # Conservative end-to-end human review time alongside SoloForge = 12 min vs avg_manual_min
    review_assisted_min = 12.0
    concurrency_gain = round(avg_manual_min / review_assisted_min, 1)

    return {
        "benchmark_note_zh": "自动耗时与红线检出率为本机实测结果；人工耗时为单人外包行业经验参考基线（非问卷统计）。",
        "benchmark_note_en": "Automated latency and redline recall/precision are measured locally; manual times are reference solo-ops estimates.",
        "case_count": len(results),
        "total_planted_redlines": total_planted,
        "total_tp": total_tp,
        "total_fp": total_fp,
        "redline_recall_pct": round(recall * 100.0, 1),
        "redline_precision_pct": round(precision * 100.0, 1),
        "total_scope_traps_caught": total_traps,
        "avg_manual_min_est": avg_manual_min,
        "avg_auto_ms": avg_auto_ms,
        "human_review_assisted_min": review_assisted_min,
        "throughput_multiplier_est": concurrency_gain,
        "cases": results,
    }
