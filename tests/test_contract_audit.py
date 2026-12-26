"""Unit tests for Module B (contract_audit.py): all 14 redlines + milestones."""

from __future__ import annotations

import math

import pytest

from soloforge.contract_audit import audit_contract, build_safe_milestones, load_redlines

REDLINE_SAMPLES = [
    ("RL01", "若发生违约，乙方承担无限连带责任并赔偿全部直接及间接损失。"),
    ("RL02", "本合同签署之日，所有开发成果的知识产权及源码即自动归甲方所有。"),
    ("RL03", "项目验收标准由甲方最终解释权决定，需做到甲方满意为止。"),
    ("RL04", "甲方在收到上游业主款项后再结算，账期 90 个自然日内付款。"),
    ("RL05", "乙方须提供永久免费维护，且质保期为 36 个月。"),
    ("RL06", "每逾期一日按合同额 1% 支付违约金。"),
    ("RL07", "甲方随时有权单方解除合同且不予支付已完工作费用。"),
    ("RL08", "交付前甲方有权提出无限次修改和免费新增功能。"),
    ("RL09", "本项目零首付，全部款项验收合格后一次性支付。"),
    ("RL10", "乙方 2 年内不得为其他跨境电商客户承接同类项目。"),
    ("RL11", "本报价含全部服务器、域名及大模型 API Token 费用。"),
    ("RL12", "口头通知变更具有同等效力，微信群需求变更无需确认。"),
    ("RL13", "本合同任何争议仅由甲方所在地法院管辖。"),
    ("RL14", "本项目全部税费全部由乙方自行承担。"),
]


def test_rules_catalog_has_14_redlines() -> None:
    rules = load_redlines()
    assert len(rules) == 14
    assert {r["id"] for r in rules} == {f"RL{i:02d}" for i in range(1, 15)}


@pytest.mark.parametrize(("expected_id", "sample"), REDLINE_SAMPLES)
def test_each_redline_rule_triggers(expected_id: str, sample: str) -> None:
    res = audit_contract(sample, total_rmb=50000)
    matched_ids = {f["id"] for f in res["findings"]}
    assert expected_id in matched_ids, f"Expected {expected_id} in {matched_ids} for: {sample}"


def test_vague_invoice_structural_rl14_check() -> None:
    res = audit_contract("合同额 30000 元，乙方需开具发票，税率及增值税类型双方另行商议。", total_rmb=30000)
    assert "RL14" in {f["id"] for f in res["findings"]}


def test_clean_contract_passes_zero_findings() -> None:
    clean = (
        "签约付 30%，测试通过付 40%，按附件清单 5 个工作日内验收合格并结清 30% 尾款后知识产权与源码归甲方。"
        "累计赔偿上限为甲方已付费用总额，不包含间接损失。90 天免费缺陷修复。开具 1% 小规模增值税普通发票。"
    )
    res = audit_contract(clean, total_rmb=40000)
    assert res["findings"] == []
    assert res["risk_score"] == 0
    assert res["risk_level"] == "low"


def test_safe_milestones_sum_exactly() -> None:
    ms = build_safe_milestones(33333.33)
    assert [m["pct"] for m in ms] == [30, 40, 30]
    assert math.isclose(sum(m["amount_rmb"] for m in ms), 33333.33, abs_tol=1e-6)
