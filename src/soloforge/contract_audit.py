"""Module B: 14-redline Chinese/English contract risk auditor & safe 30/40/30 milestones."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .llm import call_chat_completion, load_llm_config

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_redlines() -> list[dict[str, Any]]:
    with (DATA_DIR / "redlines.json").open("r", encoding="utf-8") as fh:
        return json.load(fh)


def build_safe_milestones(total_rmb: float = 40000.0) -> list[dict[str, Any]]:
    """Build a protective 30/40/30 milestone schedule tying IP handover to final settlement."""
    total = max(0.0, float(total_rmb))
    m1 = round(total * 0.30, 2)
    m2 = round(total * 0.40, 2)
    m3 = round(total - m1 - m2, 2)
    return [
        {
            "stage": "M1",
            "pct": 30,
            "amount_rmb": m1,
            "title_zh": "签约启动款",
            "title_en": "Kickoff Deposit",
            "trigger_zh": "合同签署且锁定排期后 3 个工作日内",
            "trigger_en": "Within 3 business days of signing",
            "gate_zh": "到账后启动开发，首付款原则上不予退还",
            "gate_en": "Work begins on cleared deposit; non-refundable",
        },
        {
            "stage": "M2",
            "pct": 40,
            "amount_rmb": m2,
            "title_zh": "测试环境演示款",
            "title_en": "Staging Demo Milestone",
            "trigger_zh": "核心模块上线测试环境并完成联调演示",
            "trigger_en": "Core workflow demo live on staging environment",
            "gate_zh": "仅开放测试环境访问，暂不移交生产源码",
            "gate_en": "Staging access only; production source withheld",
        },
        {
            "stage": "M3",
            "pct": 30,
            "amount_rmb": m3,
            "title_zh": "验收交付尾款",
            "title_en": "Final Acceptance Settlement",
            "trigger_zh": "按清单 5 个工作日内完成验收（超时默示通过）",
            "trigger_en": "Checklist sign-off within 5 business days (or deemed accepted)",
            "gate_zh": "款项全额结清当日移交生产源码、文档与知识产权",
            "gate_en": "IP & full source transferred immediately upon cleared final payment",
        },
    ]


def audit_contract(
    contract_text: str,
    total_rmb: float = 40000.0,
    use_llm: bool = False,
) -> dict[str, Any]:
    """Scan contract text against 14 legal/business redlines and compute risk score."""
    text = (contract_text or "").strip()
    rules = load_redlines()
    findings: list[dict[str, Any]] = []
    penalty = 0

    for rule in rules:
        match = re.search(rule["pattern"], text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            start = max(0, match.start() - 10)
            end = min(len(text), match.end() + 10)
            snippet = text[start:end].replace("\n", " ").strip()
            findings.append(
                {
                    "id": rule["id"],
                    "severity": rule["severity"],
                    "weight": rule["weight"],
                    "title_zh": rule["title_zh"],
                    "title_en": rule["title_en"],
                    "category_zh": rule["category_zh"],
                    "category_en": rule["category_en"],
                    "matched": match.group(0),
                    "snippet": snippet,
                    "risk_zh": rule["risk_zh"],
                    "risk_en": rule["risk_en"],
                    "fix_zh": rule["fix_zh"],
                    "fix_en": rule["fix_en"],
                }
            )
            penalty += int(rule["weight"])

    # Additional structural check for RL14: mentions invoice/VAT amounts vaguely without invoice type
    already_rl14 = any(f["id"] == "RL14" for f in findings)
    if not already_rl14 and text:
        has_money = bool(re.search(r"元|RMB|¥|合同额|费用|付款", text, flags=re.IGNORECASE))
        has_specific_vat = bool(re.search(r"1%|3%|6%|专票|普票|普通发票|专用发票|VAT", text, flags=re.IGNORECASE))
        if has_money and re.search(r"发票|税率|另行商议|增值税", text, flags=re.IGNORECASE) and not has_specific_vat:
            rl14 = next(r for r in rules if r["id"] == "RL14")
            findings.append(
                {
                    "id": rl14["id"],
                    "severity": rl14["severity"],
                    "weight": rl14["weight"],
                    "title_zh": rl14["title_zh"],
                    "title_en": rl14["title_en"],
                    "category_zh": rl14["category_zh"],
                    "category_en": rl14["category_en"],
                    "matched": "税率/开票类型未明确",
                    "snippet": "合同提及发票/税率，但未明确 1%/3% 普票或 6% 专票",
                    "risk_zh": rl14["risk_zh"],
                    "risk_en": rl14["risk_en"],
                    "fix_zh": rl14["fix_zh"],
                    "fix_en": rl14["fix_en"],
                }
            )
            penalty += int(rl14["weight"])

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda item: (severity_order.get(item["severity"], 9), item["id"]))

    risk_score = min(100, penalty)
    if risk_score >= 60 or any(f["severity"] == "critical" for f in findings):
        risk_level = "high"
        verdict_zh = "禁止直接签署：存在严重权责失衡条款，建议逐条替换后再推进。"
        verdict_en = "Do not sign as drafted: critical exposure clauses require redlining first."
    elif risk_score >= 25 or any(f["severity"] == "high" for f in findings):
        risk_level = "medium"
        verdict_zh = "谨慎签署：建议补齐关键风控条款与 30/40/30 分期约定。"
        verdict_en = "Negotiate revisions: clarify high-risk clauses and lock 30/40/30 milestones."
    else:
        risk_level = "low"
        verdict_zh = "条款基本健康：未触发重大红线，建议签前复核附件验收清单。"
        verdict_en = "Healthy draft: no major redlines triggered; double-check acceptance appendix."

    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1

    llm_note = None
    mode = "offline-deterministic"
    if use_llm and load_llm_config().enabled:
        resp = call_chat_completion(
            "你是务实的软件外包合同审校律师，请用2句中文总结最优先要改的条款。",
            json.dumps({"risk_score": risk_score, "findings": [f["id"] + ":" + f["title_zh"] for f in findings]}, ensure_ascii=False),
        )
        mode = resp["mode"]
        llm_note = resp["content"]

    return {
        "mode": mode,
        "rules_checked": len(rules),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "verdict_zh": verdict_zh,
        "verdict_en": verdict_en,
        "counts": counts,
        "findings": findings,
        "safe_milestones": build_safe_milestones(total_rmb),
        "llm_note": llm_note,
    }
