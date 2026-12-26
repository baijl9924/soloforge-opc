"""Command-line interface for 独行工坊 SoloForge."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .cashflow import CashflowStore, simulate_cashflow_runway
from .contract_audit import audit_contract
from .quoting import parse_and_quote, quote_to_csv, quote_to_markdown
from .server import serve
from .workflow_bench import load_presets, run_benchmark_suite, run_three_agent_pipeline


def _read_text(text: str | None, file_path: str | None) -> str:
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    return text or ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="soloforge",
        description="独行工坊 SoloForge: 一人公司 AI 商业运营与智能体自动化工作台",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_quote = sub.add_parser("quote", help="拆解客户需求并输出 PERT 三档含税报价")
    p_quote.add_argument("--text", help="客户 RFP 文本")
    p_quote.add_argument("--file", help="客户 RFP 文本文件路径")
    p_quote.add_argument("--rate", type=float, default=1500.0, help="标准人天单价 (RMB)")
    p_quote.add_argument("--cost", type=float, default=2000.0, help="直接成本估算 (RMB)")
    p_quote.add_argument("--format", choices=["json", "markdown", "csv"], default="markdown")

    p_audit = sub.add_parser("audit", help="扫描中文/英文合同中的 14 类高风险红线")
    p_audit.add_argument("--text", help="合同文本")
    p_audit.add_argument("--file", help="合同文本文件路径")
    p_audit.add_argument("--amount", type=float, default=40000.0, help="合同总额 (RMB)")

    p_cf = sub.add_parser("cashflow", help="运行 90 天现金流跑道与延期压测")
    p_cf.add_argument("--delay", type=int, default=30, help="大客户回款延期天数")
    p_cf.add_argument("--target", choices=["largest", "top2", "all_overdue"], default="largest")
    p_cf.add_argument("--sims", type=int, default=400)

    p_pipe = sub.add_parser("pipeline", help="运行三 Agent 联合审批闭环")
    p_pipe.add_argument("--scenario", default="rag-enterprise")

    p_bench = sub.add_parser("bench", help="运行 12 组 OPC 效能基准测试")
    p_bench.add_argument("--json", action="store_true", help="输出原始 JSON")

    p_serve = sub.add_parser("serve", help="启动本地 REST API 与 Web 工作台")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8787)
    p_serve.add_argument("--db", default="soloforge_local.db")

    args = parser.parse_args(argv)

    if args.cmd == "quote":
        res = parse_and_quote(_read_text(args.text, args.file), day_rate=args.rate, direct_cost=args.cost)
        if args.format == "markdown":
            print(quote_to_markdown(res))
        elif args.format == "csv":
            print(quote_to_csv(res))
        else:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "audit":
        res = audit_contract(_read_text(args.text, args.file), total_rmb=args.amount)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "cashflow":
        store = CashflowStore(":memory:")
        store.seed_from_default()
        res = simulate_cashflow_runway(
            store.export_ledger(),
            horizon_days=90,
            simulations=args.sims,
            delay_days=args.delay,
            delay_target=args.target,
        )
        store.close()
        print(json.dumps({k: v for k, v in res.items() if not k.endswith("_curve")}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "pipeline":
        presets = load_presets()
        sc = next((s for s in presets["scenarios"] if s["id"] == args.scenario), presets["scenarios"][0])
        res = run_three_agent_pipeline(sc["name_zh"], sc["rfp_zh"], sc["contract_zh"], sc["day_rate"], sc["direct_cost"])
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "bench":
        report = run_benchmark_suite()
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("=== 独行工坊 SoloForge · 12 组一人公司效能基准 ===")
            print(f"用例总数：{report['case_count']} | 植入红线：{report['total_planted_redlines']} 项")
            print(f"红线检出率 (Recall)：{report['redline_recall_pct']}% | 精确率 (Precision)：{report['redline_precision_pct']}%")
            print(f"累计识别范围隐患：{report['total_scope_traps_caught']} 项")
            print(f"单案平均自动耗时：{report['avg_auto_ms']} ms（对比人工参考基线 {report['avg_manual_min_est']} min）")
            print(f"单人复核辅助估算吞吐提升：{report['throughput_multiplier_est']}x")
            print("-" * 74)
            print(f"{'ID':<5} {'场景':<22} {'红线TP/植入':<11} {'隐患':<4} {'自动(ms)':<9} {'结论'}")
            for c in report["cases"]:
                print(f"{c['id']:<5} {c['name_zh'][:14]:<22} {c['tp']}/{len(c['planted_redlines']):<9} {c['traps_caught']:<4} {c['auto_ms']:<9.2f} {c['verdict']}")
        return 0

    if args.cmd == "serve":
        serve(host=args.host, port=args.port, db_path=args.db)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
