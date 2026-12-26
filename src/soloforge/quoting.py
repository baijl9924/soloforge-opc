"""Module A: Client RFP breakdown, scope-creep detection, PERT estimation & China tax-aware RMB quotes."""

from __future__ import annotations

import csv
import io
import json
import math
import re
from pathlib import Path
from typing import Any

from .llm import call_chat_completion, load_llm_config

DATA_DIR = Path(__file__).resolve().parent / "data"

# Each tuple: (id, name_zh, name_en, regex_pattern, optimistic_days, likely_days, pessimistic_days, core)
DELIVERABLE_RULES: list[tuple[str, str, str, str, float, float, float, bool]] = [
    ("D01", "需求梳理与架构设计", "Discovery & Architecture", r".*", 1.0, 1.5, 3.0, True),
    ("D02", "文档解析与向量化管线", "Document Parsing & Vector Pipeline", r"PDF|Word|Excel|解析|入库|向量|RAG|vector|parsing|manual", 2.0, 3.5, 6.0, True),
    ("D03", "检索问答与引用溯源", "Retrieval QA & Citations", r"检索|问答|引用|溯源|RAG|citation|QA|知识库|knowledge base", 2.0, 3.0, 5.5, True),
    ("D04", "权限隔离与管理后台", "RBAC & Admin Console", r"RBAC|权限|后台|日志|审计|admin|audit|多租户|tenant|看板|dashboard", 2.0, 3.5, 6.0, True),
    ("D05", "多语言与多币种结算", "Localization & Multi-Currency Checkout", r"多语言|英/德/法|localization|Stripe|PayPal|微信支付|结算|checkout|payment|billing", 2.0, 3.5, 6.0, True),
    ("D06", "SEO/营销与消息触达", "SEO, Email & Notifications", r"SEO|邮件|营销|短信|订阅消息|通知|push|email|notification|webhook", 1.0, 2.0, 3.5, False),
    ("D07", "移动端/小程序核心流程", "Mini Program / Mobile Core Flows", r"小程序|H5|预约|核销|课程|排班|扫码|booking|mobile|Mini Program", 2.5, 4.0, 7.0, True),
    ("D08", "边缘模型量化与性能调优", "Edge Model Quantization & Tuning", r"YOLOv8|ONNX|量化|RK3588|FPS|视觉|算法|vision|quantization|edge", 3.0, 5.0, 9.0, True),
    ("D09", "固件通信与协议对接", "Firmware Protocol & Host Bridge", r"固件|串口|MQTT|协议|上位机|标定|firmware|UART|protocol|hardware", 2.0, 3.5, 6.5, True),
    ("D10", "报表/数据导出与可视化", "Reporting, Export & Analytics", r"报表|导出|Excel|统计|提成|大屏|图表|可视化|analytics|export|report", 1.5, 2.5, 4.0, False),
    ("D11", "第三方系统/IM 集成", "Third-Party IM / Bot Integration", r"企业微信|飞书|机器人|bot|Feishu|WeCom|API\s*对接|OCR|转写|integration", 1.5, 2.5, 4.5, False),
    ("D12", "部署交付、测试与操作文档", "Deployment, Testing & Handover Docs", r"Docker|部署|上线|手册|文档|源码|培训|deploy|manual|docs|handover", 1.0, 2.0, 3.5, True),
]

SCOPE_TRAP_RULES: list[tuple[str, str, str, str, float]] = [
    ("T01", "未定边界的历史数据免费清洗", "Unbounded Legacy Data Cleaning", r"免费.{0,12}(?:清洗|洗|搬运)|历史.{0,12}(?:500|1000|2000).{0,10}(?:PDF|单据|SKU)|clean \d+ legacy|migrate \d+ competitor", 0.12),
    ("T02", "模糊的后续新增模块承诺", "Open-Ended Future Modules", r"顺便|再看情况|可能还要|后面.*加个|maybe add|later.*module|second chip", 0.10),
    ("T03", "长期/永久免费维护预期", "Free Long-Term Maintenance Expectation", r"长期免费维护|永久免费|质保两年|免费改版|free long-term maintenance|2-year free", 0.10),
    ("T04", "无样机/无素材前置条件", "Missing Samples or Source Assets", r"先不给样机|without providing hardware|搬运竞品|素材也做掉|ad creatives", 0.08),
    ("T05", "紧迫上线档期风险", "Compressed Go-Live Deadline", r"赶黑五|下个月.*上线|尽快上线|before Black Friday|urgent deadline", 0.08),
    ("T06", "隐性免费营销/裂变附加项", "Unpriced Growth / Referral Add-on", r"免费送个.*分销|裂变|referral feature|viral", 0.07),
]

TAX_PROFILES: list[dict[str, Any]] = [
    {
        "id": "sole_1pct",
        "name_zh": "个体户/小规模（1% 普票）",
        "name_en": "Sole Prop / Small-Scale (1% VAT)",
        "vat_rate": 0.01,
        "surcharge_ratio": 0.06,  # 六税两费减半后附加税约占增值税 6%
        "income_tax_rate": 0.015,  # 核定征收估算参考口径
        "note_zh": "常见小规模/个体户减按 1% 口径，附加税减半估算，个税按核定 1.5% 测算。",
        "note_en": "Illustrative 1% VAT small-scale rate with halved surcharges and ~1.5% estimated income tax.",
    },
    {
        "id": "small_3pct",
        "name_zh": "小规模纳税人（3% 征收率）",
        "name_en": "Small-Scale Taxpayer (3% VAT)",
        "vat_rate": 0.03,
        "surcharge_ratio": 0.06,
        "income_tax_rate": 0.025,
        "note_zh": "按法定 3% 征收率测算，不含免税额度抵扣，用于保守报价评估。",
        "note_en": "Conservative 3% statutory VAT rate excluding quarterly exemption thresholds.",
    },
    {
        "id": "general_6pct",
        "name_zh": "一般纳税人（6% 现代服务专票）",
        "name_en": "General Taxpayer (6% Special VAT)",
        "vat_rate": 0.06,
        "surcharge_ratio": 0.12,
        "income_tax_rate": 0.05,  # 小微企业应纳税所得额减按实际税负估算
        "note_zh": "客户要求 6% 专票时，不含税收入 = 含税价 / 1.06，附加税按 12% 估算。",
        "note_en": "6% special VAT invoice for enterprise clients; net revenue = gross / 1.06.",
    },
]


def _round2(value: float) -> float:
    return round(value + 1e-12, 2)


def _round_rmb(value: float) -> int:
    return int(round(value / 100.0) * 100)


def compute_tax_breakdown(gross_rmb: float, direct_cost: float = 0.0) -> list[dict[str, Any]]:
    """Compute side-by-side China VAT & net-margin comparison for a gross RMB quote."""
    gross = max(0.0, float(gross_rmb))
    cost = max(0.0, float(direct_cost))
    results: list[dict[str, Any]] = []
    for profile in TAX_PROFILES:
        rate = profile["vat_rate"]
        net_of_vat = gross / (1.0 + rate)
        vat = gross - net_of_vat
        surcharge = vat * profile["surcharge_ratio"]
        income_tax = max(0.0, net_of_vat - cost) * profile["income_tax_rate"]
        take_home = net_of_vat - surcharge - cost - income_tax
        margin_pct = (take_home / gross * 100.0) if gross > 0 else 0.0
        results.append(
            {
                "id": profile["id"],
                "name_zh": profile["name_zh"],
                "name_en": profile["name_en"],
                "vat_rate": rate,
                "gross_rmb": _round2(gross),
                "net_of_vat_rmb": _round2(net_of_vat),
                "vat_rmb": _round2(vat),
                "surcharge_rmb": _round2(surcharge),
                "direct_cost_rmb": _round2(cost),
                "income_tax_est_rmb": _round2(income_tax),
                "take_home_rmb": _round2(take_home),
                "net_margin_pct": _round2(margin_pct),
                "note_zh": profile["note_zh"],
                "note_en": profile["note_en"],
            }
        )
    return results


def parse_and_quote(
    rfp_text: str,
    day_rate: float = 1500.0,
    direct_cost: float = 2000.0,
    use_llm: bool = False,
) -> dict[str, Any]:
    """Parse raw Chinese/English client RFP and emit PERT estimates, traps, tiers & tax table."""
    text = (rfp_text or "").strip()
    rate = max(300.0, float(day_rate))
    cost = max(0.0, float(direct_cost))

    deliverables: list[dict[str, Any]] = []
    for code, name_zh, name_en, pattern, opt, likely, pess, core in DELIVERABLE_RULES:
        if code == "D01" or re.search(pattern, text, flags=re.IGNORECASE):
            expected = (opt + 4.0 * likely + pess) / 6.0
            sd = (pess - opt) / 6.0
            deliverables.append(
                {
                    "id": code,
                    "name_zh": name_zh,
                    "name_en": name_en,
                    "core": core,
                    "optimistic": opt,
                    "likely": likely,
                    "pessimistic": pess,
                    "expected": _round2(expected),
                    "sd": _round2(sd),
                    "variance": _round2(sd * sd),
                }
            )

    # Guarantee at least a minimal implementation item beyond discovery for short RFPs
    if len(deliverables) == 1:
        opt, likely, pess = 2.0, 4.0, 7.0
        exp = (opt + 4.0 * likely + pess) / 6.0
        sd = (pess - opt) / 6.0
        deliverables.append(
            {
                "id": "D99",
                "name_zh": "核心定制开发与联调",
                "name_en": "Core Custom Implementation",
                "core": True,
                "optimistic": opt,
                "likely": likely,
                "pessimistic": pess,
                "expected": _round2(exp),
                "sd": _round2(sd),
                "variance": _round2(sd * sd),
            }
        )

    traps: list[dict[str, Any]] = []
    trap_buffer = 0.0
    for code, name_zh, name_en, pattern, risk_ratio in SCOPE_TRAP_RULES:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            traps.append(
                {
                    "id": code,
                    "name_zh": name_zh,
                    "name_en": name_en,
                    "matched": match.group(0),
                    "buffer_pct": int(round(risk_ratio * 100)),
                }
            )
            trap_buffer += risk_ratio

    trap_buffer = min(0.35, trap_buffer)
    total_expected = sum(d["expected"] for d in deliverables)
    total_variance = sum(d["variance"] for d in deliverables)
    total_sd = math.sqrt(total_variance)

    core_expected = sum(d["expected"] for d in deliverables if d["core"])
    p50_days = total_expected
    p85_days = total_expected + 1.04 * total_sd
    p95_days = total_expected + 1.65 * total_sd

    basic_gross = _round_rmb(core_expected * rate * 0.95 + cost)
    std_gross = _round_rmb((p85_days * rate) * (1.0 + trap_buffer) + cost)
    flagship_gross = _round_rmb((p95_days * rate * 1.22) * (1.0 + trap_buffer + 0.08) + cost)

    # Ensure strictly monotonic tiers
    if std_gross <= basic_gross:
        std_gross = basic_gross + 2000
    if flagship_gross <= std_gross:
        flagship_gross = std_gross + 4000

    tiers = [
        {
            "id": "basic",
            "name_zh": "基础版 · 核心 MVP",
            "name_en": "Basic · Core MVP",
            "days": _round2(core_expected),
            "confidence": "P50 (core)",
            "gross_rmb": basic_gross,
            "scope_zh": "仅包含核心功能与基础部署文档，不含增值模块与免费历史数据清洗，含 1 轮修改与 30 天缺陷修复。",
            "scope_en": "Core deliverables and deployment docs only; 1 revision round and 30-day bug warranty.",
            "tax_comparison": compute_tax_breakdown(basic_gross, cost),
        },
        {
            "id": "standard",
            "name_zh": "标准版 · 风控缓冲",
            "name_en": "Standard · Buffered",
            "days": _round2(p85_days),
            "confidence": "P85",
            "gross_rmb": std_gross,
            "scope_zh": "完整需求清单 + PERT P85 工期缓冲 + 范围蔓延保护金，含 2 轮集中修改与 90 天缺陷修复。",
            "scope_en": "Full scope with P85 PERT buffer and scope-trap reserve; 2 revision rounds and 90-day warranty.",
            "tax_comparison": compute_tax_breakdown(std_gross, cost),
        },
        {
            "id": "flagship",
            "name_zh": "旗舰版 · 全托管 SLA",
            "name_en": "Flagship · Full SLA",
            "days": _round2(p95_days),
            "confidence": "P95",
            "gross_rmb": flagship_gross,
            "scope_zh": "完整交付 + 自动化回归测试 + 源码级技术交接 + 6 个月优先响应 SLA。",
            "scope_en": "Full scope, automated regression tests, architecture handover, and 6-month priority SLA.",
            "tax_comparison": compute_tax_breakdown(flagship_gross, cost),
        },
    ]

    llm_summary = None
    mode = "offline-deterministic"
    if use_llm and load_llm_config().enabled:
        llm_resp = call_chat_completion(
            "你是资深一人公司商务报价顾问，请基于输入的拆解结果给出2句精炼的谈判与范围控制建议（中文）。",
            json.dumps({"rfp": text, "traps": traps, "tiers": [t["gross_rmb"] for t in tiers]}, ensure_ascii=False),
        )
        mode = llm_resp["mode"]
        llm_summary = llm_resp["content"]

    return {
        "mode": mode,
        "day_rate": rate,
        "direct_cost": cost,
        "deliverables": deliverables,
        "scope_traps": traps,
        "trap_buffer_pct": int(round(trap_buffer * 100)),
        "pert": {
            "expected_days": _round2(total_expected),
            "core_days": _round2(core_expected),
            "sd_days": _round2(total_sd),
            "variance": _round2(total_variance),
            "p50_days": _round2(p50_days),
            "p85_days": _round2(p85_days),
            "p95_days": _round2(p95_days),
        },
        "tiers": tiers,
        "llm_note": llm_summary,
    }


def quote_to_markdown(quote: dict[str, Any], title: str = "独行工坊 SoloForge 报价单") -> str:
    """Export quotation as clean Markdown table."""
    lines = [
        f"# {title}",
        "",
        f"模式：`{quote['mode']}` | 标准人天单价：¥{quote['day_rate']:,.0f} | 预估直接成本：¥{quote['direct_cost']:,.0f}",
        "",
        "## 一、PERT 三点工期拆解",
        "",
        "| 编号 | 交付模块 | 核心 | O (乐观) | M (最可能) | P (悲观) | E (期望) | SD |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for d in quote["deliverables"]:
        core_flag = "是" if d["core"] else "可选"
        lines.append(
            f"| {d['id']} | {d['name_zh']} | {core_flag} | {d['optimistic']} | {d['likely']} | {d['pessimistic']} | {d['expected']} | {d['sd']} |"
        )
    pert = quote["pert"]
    lines.extend(
        [
            "",
            f"合计期望工期：{pert['expected_days']} 人天 | 组合标准差：{pert['sd_days']} | P85：{pert['p85_days']} 人天 | P95：{pert['p95_days']} 人天",
            "",
            "## 二、三档含税报价方案",
            "",
            "| 方案 | 置信度 | 估算人天 | 含税报价 (RMB) | 1%普票预估净到手 | 6%专票预估净到手 |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for t in quote["tiers"]:
        net_1 = t["tax_comparison"][0]["take_home_rmb"]
        net_6 = t["tax_comparison"][2]["take_home_rmb"]
        lines.append(
            f"| {t['name_zh']} | {t['confidence']} | {t['days']} | ¥{t['gross_rmb']:,.0f} | ¥{net_1:,.2f} | ¥{net_6:,.2f} |"
        )
    if quote["scope_traps"]:
        lines.extend(["", "## 三、识别到的范围蔓延隐患", ""])
        for trap in quote["scope_traps"]:
            lines.append(f"- {trap['id']} {trap['name_zh']}（命中：`{trap['matched']}`，建议缓冲 +{trap['buffer_pct']}%）")
    return "\n".join(lines) + "\n"


def quote_to_csv(quote: dict[str, Any]) -> str:
    """Export deliverables and PERT calculations as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Deliverable_ZH", "Deliverable_EN", "Core", "Optimistic", "Likely", "Pessimistic", "Expected", "SD"])
    for d in quote["deliverables"]:
        writer.writerow(
            [d["id"], d["name_zh"], d["name_en"], d["core"], d["optimistic"], d["likely"], d["pessimistic"], d["expected"], d["sd"]]
        )
    return buf.getvalue()
