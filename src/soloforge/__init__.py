"""独行工坊 SoloForge: Chinese-first AI operations workbench for one-person companies."""

from .cashflow import CashflowStore, compute_aging_buckets, simulate_cashflow_runway
from .contract_audit import audit_contract, build_safe_milestones, load_redlines
from .quoting import compute_tax_breakdown, parse_and_quote, quote_to_csv, quote_to_markdown
from .workflow_bench import run_benchmark_suite, run_three_agent_pipeline

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CashflowStore",
    "audit_contract",
    "build_safe_milestones",
    "compute_aging_buckets",
    "compute_tax_breakdown",
    "load_redlines",
    "parse_and_quote",
    "quote_to_csv",
    "quote_to_markdown",
    "run_benchmark_suite",
    "run_three_agent_pipeline",
    "simulate_cashflow_runway",
]
