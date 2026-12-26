"""Module C: SQLite OPC ledger, receivables aging & deterministic Monte Carlo 90-day runway stress tests."""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent / "data"


class Mulberry32:
    """Deterministic 32-bit PRNG matching docs/engine.js bit-for-bit."""

    def __init__(self, seed: int = 20270110) -> None:
        self.state = seed & 0xFFFFFFFF

    def next_float(self) -> float:
        self.state = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t = (t ^ ((t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        out = (t ^ (t >> 14)) & 0xFFFFFFFF
        return out / 4294967296.0

    def randint(self, low: int, high: int) -> int:
        span = high - low + 1
        return low + int(self.next_float() * span)


def _parse_date(iso: str) -> dt.date:
    return dt.date.fromisoformat(iso[:10])


def compute_aging_buckets(receivables: list[dict[str, Any]], as_of: str) -> dict[str, Any]:
    """Classify receivables into current / 0-30 / 31-60 / 60+ overdue buckets."""
    ref = _parse_date(as_of)
    buckets = {
        "current": {"amount": 0.0, "count": 0},
        "d0_30": {"amount": 0.0, "count": 0},
        "d31_60": {"amount": 0.0, "count": 0},
        "d60_plus": {"amount": 0.0, "count": 0},
    }
    enriched: list[dict[str, Any]] = []
    for rec in receivables:
        if rec.get("status") == "paid":
            continue
        due = _parse_date(rec["due_date"])
        days_overdue = (ref - due).days
        amt = float(rec["amount"])
        if days_overdue <= 0:
            bucket = "current"
        elif days_overdue <= 30:
            bucket = "d0_30"
        elif days_overdue <= 60:
            bucket = "d31_60"
        else:
            bucket = "d60_plus"
        buckets[bucket]["amount"] = round(buckets[bucket]["amount"] + amt, 2)
        buckets[bucket]["count"] += 1
        enriched.append({**rec, "days_overdue": max(0, days_overdue), "days_from_now": (due - ref).days, "bucket": bucket})

    total_ar = round(sum(b["amount"] for b in buckets.values()), 2)
    overdue_ar = round(buckets["d0_30"]["amount"] + buckets["d31_60"]["amount"] + buckets["d60_plus"]["amount"], 2)
    return {
        "as_of": ref.isoformat(),
        "total_receivables": total_ar,
        "overdue_receivables": overdue_ar,
        "buckets": buckets,
        "items": enriched,
    }


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * pct
    lo = int(idx)
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = idx - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def simulate_cashflow_runway(
    ledger: dict[str, Any],
    horizon_days: int = 90,
    simulations: int = 400,
    delay_days: int = 0,
    delay_target: str = "largest",
    expense_shock_pct: float = 0.0,
    seed: int = 20270110,
) -> dict[str, Any]:
    """Run deterministic Monte Carlo 90-day cashflow simulation with stress toggles."""
    as_of = ledger["as_of"]
    ref = _parse_date(as_of)
    opening_cash = float(ledger["opening_cash"])
    safety_reserve = float(ledger["safety_reserve"])
    monthly_fixed = sum(float(c["amount"]) for c in ledger["monthly_fixed_costs"])
    daily_burn = (monthly_fixed * (1.0 + max(0.0, float(expense_shock_pct)))) / 30.0

    aging = compute_aging_buckets(ledger["receivables"], as_of)
    pending = sorted(aging["items"], key=lambda r: float(r["amount"]), reverse=True)
    target_ids: set[str] = set()
    if delay_days > 0 and pending:
        if delay_target == "largest":
            target_ids.add(pending[0]["id"])
        elif delay_target == "top2":
            target_ids.update(r["id"] for r in pending[:2])
        elif delay_target == "all_overdue":
            target_ids.update(r["id"] for r in pending if r["days_overdue"] > 0)
        else:
            target_ids.add(delay_target)

    rng = Mulberry32(seed)
    paths: list[list[float]] = [[] for _ in range(horizon_days + 1)]
    below_reserve_runs = 0
    below_zero_runs = 0

    for _ in range(simulations):
        inflows = [0.0] * (horizon_days + 1)
        for rec in pending:
            base_day = rec["days_from_now"]
            if base_day < 0:
                # Already overdue: realistic collection lag depends on risk level
                if rec["risk"] == "high":
                    base_day = 22
                elif rec["risk"] == "medium":
                    base_day = 12
                else:
                    base_day = 6
            jitter = rng.randint(-4, 14 if rec["risk"] == "high" else (9 if rec["risk"] == "medium" else 5))
            extra_delay = delay_days if rec["id"] in target_ids else 0
            # Small chance a high-risk receivable slips beyond 90d entirely
            slip_extra = 35 if (rec["risk"] == "high" and rng.next_float() < 0.12) else 0
            pay_day = max(1, base_day + jitter + extra_delay + slip_extra)
            if pay_day <= horizon_days:
                inflows[pay_day] += float(rec["amount"])

        bal = opening_cash
        hit_reserve = False
        hit_zero = False
        paths[0].append(bal)
        if bal < safety_reserve:
            hit_reserve = True
        if bal < 0:
            hit_zero = True
        for d in range(1, horizon_days + 1):
            bal = bal + inflows[d] - daily_burn
            paths[d].append(bal)
            if bal < safety_reserve:
                hit_reserve = True
            if bal < 0:
                hit_zero = True
        if hit_reserve:
            below_reserve_runs += 1
        if hit_zero:
            below_zero_runs += 1

    p10_curve: list[float] = []
    p50_curve: list[float] = []
    p90_curve: list[float] = []
    crunch_day_p10: int | None = None
    zero_day_p10: int | None = None
    for d in range(horizon_days + 1):
        col = sorted(paths[d])
        p10 = _percentile(col, 0.10)
        p50 = _percentile(col, 0.50)
        p90 = _percentile(col, 0.90)
        p10_curve.append(p10)
        p50_curve.append(p50)
        p90_curve.append(p90)
        if crunch_day_p10 is None and p10 < safety_reserve:
            crunch_day_p10 = d
        if zero_day_p10 is None and p10 < 0:
            zero_day_p10 = d

    min_p10 = min(p10_curve)
    min_p50 = min(p50_curve)
    crunch_date_p10 = (ref + dt.timedelta(days=crunch_day_p10)).isoformat() if crunch_day_p10 is not None else None
    zero_date_p10 = (ref + dt.timedelta(days=zero_day_p10)).isoformat() if zero_day_p10 is not None else None

    actions_zh: list[str] = []
    actions_en: list[str] = []
    if zero_day_p10 is not None:
        actions_zh.append(f"紧急预警：P10 情景将在第 {zero_day_p10} 天（{zero_date_p10}）跌破 0 元，立即暂停非刚性算力与订阅支出并催收逾期款。")
        actions_en.append(f"Critical: P10 breaches RMB 0 on day {zero_day_p10} ({zero_date_p10}). Freeze discretionary spend and escalate overdue invoices.")
    elif crunch_day_p10 is not None:
        actions_zh.append(f"现金缓冲预警：P10 情景将在第 {crunch_day_p10} 天（{crunch_date_p10}）低于安全线 ¥{safety_reserve:,.0f}，建议提前收款或拆小阶段里程碑。")
        actions_en.append(f"Buffer warning: P10 drops below reserve (RMB {safety_reserve:,.0f}) on day {crunch_day_p10} ({crunch_date_p10}). Pull milestone collection forward.")
    if aging["buckets"]["d31_60"]["amount"] + aging["buckets"]["d60_plus"]["amount"] > 0:
        amt = aging["buckets"]["d31_60"]["amount"] + aging["buckets"]["d60_plus"]["amount"]
        actions_zh.append(f"账龄超过 30 天的应收款合计 ¥{amt:,.0f}，发送书面付款提醒并暂缓新需求交付/源码移交。")
        actions_en.append(f"RMB {amt:,.0f} is >30 days overdue. Send written dunning notice and pause extra scope/source handover.")
    if not actions_zh:
        actions_zh.append("未来 90 天现金流处于安全区间，建议维持 30/40/30 收款纪律并保持 2-3 个月固定开支准备金。")
        actions_en.append("90-day runway stays healthy. Maintain 30/40/30 milestone billing and 2-3 months of cash reserve.")

    return {
        "as_of": ref.isoformat(),
        "horizon_days": horizon_days,
        "simulations": simulations,
        "opening_cash": round(opening_cash, 2),
        "safety_reserve": round(safety_reserve, 2),
        "monthly_fixed_cost": round(monthly_fixed * (1.0 + max(0.0, float(expense_shock_pct))), 2),
        "daily_burn": round(daily_burn, 2),
        "delay_days": delay_days,
        "delay_target": delay_target,
        "delayed_ids": sorted(target_ids),
        "aging": aging,
        "p10_curve": p10_curve,
        "p50_curve": p50_curve,
        "p90_curve": p90_curve,
        "min_p10_balance": round(min_p10, 2),
        "min_p50_balance": round(min_p50, 2),
        "end_p50_balance": p50_curve[-1],
        "crunch_day_p10": crunch_day_p10,
        "crunch_date_p10": crunch_date_p10,
        "zero_day_p10": zero_day_p10,
        "zero_date_p10": zero_date_p10,
        "prob_below_reserve": round(below_reserve_runs / simulations, 4),
        "prob_below_zero": round(below_zero_runs / simulations, 4),
        "actions_zh": actions_zh,
        "actions_en": actions_en,
    }


class CashflowStore:
    """SQLite-backed OPC ledger storing projects, receivables, fixed costs, and agent audit logs."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS receivables (
                id TEXT PRIMARY KEY,
                client_zh TEXT NOT NULL,
                client_en TEXT NOT NULL,
                project_zh TEXT NOT NULL,
                project_en TEXT NOT NULL,
                amount REAL NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                risk TEXT NOT NULL DEFAULT 'medium'
            );
            CREATE TABLE IF NOT EXISTS fixed_costs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name_zh TEXT NOT NULL,
                name_en TEXT NOT NULL,
                amount REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS agent_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_at TEXT NOT NULL,
                case_name TEXT NOT NULL,
                quote_std_rmb REAL NOT NULL,
                risk_score INTEGER NOT NULL,
                verdict TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def seed_from_default(self) -> None:
        with (DATA_DIR / "presets.json").open("r", encoding="utf-8") as fh:
            default_ledger = json.load(fh)["default_ledger"]
        self.conn.execute("DELETE FROM meta")
        self.conn.execute("DELETE FROM receivables")
        self.conn.execute("DELETE FROM fixed_costs")
        self.conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", ("as_of", default_ledger["as_of"]))
        self.conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", ("opening_cash", str(default_ledger["opening_cash"])))
        self.conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", ("safety_reserve", str(default_ledger["safety_reserve"])))
        for item in default_ledger["monthly_fixed_costs"]:
            self.conn.execute(
                "INSERT INTO fixed_costs (name_zh, name_en, amount) VALUES (?, ?, ?)",
                (item["name_zh"], item["name_en"], item["amount"]),
            )
        for rec in default_ledger["receivables"]:
            self.conn.execute(
                """
                INSERT INTO receivables (id, client_zh, client_en, project_zh, project_en, amount, due_date, status, risk)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["id"],
                    rec["client_zh"],
                    rec["client_en"],
                    rec["project_zh"],
                    rec["project_en"],
                    rec["amount"],
                    rec["due_date"],
                    rec["status"],
                    rec["risk"],
                ),
            )
        self.conn.commit()

    def add_receivable(
        self,
        rec_id: str,
        client_zh: str,
        project_zh: str,
        amount: float,
        due_date: str,
        status: str = "pending",
        risk: str = "low",
        client_en: str | None = None,
        project_en: str | None = None,
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO receivables
            (id, client_zh, client_en, project_zh, project_en, amount, due_date, status, risk)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec_id,
                client_zh,
                client_en or client_zh,
                project_zh,
                project_en or project_zh,
                float(amount),
                due_date,
                status,
                risk,
            ),
        )
        self.conn.commit()

    def mark_paid(self, rec_id: str) -> None:
        self.conn.execute("UPDATE receivables SET status = 'paid' WHERE id = ?", (rec_id,))
        self.conn.commit()

    def export_ledger(self) -> dict[str, Any]:
        meta = {row["key"]: row["value"] for row in self.conn.execute("SELECT key, value FROM meta")}
        costs = [
            {"name_zh": r["name_zh"], "name_en": r["name_en"], "amount": r["amount"]}
            for r in self.conn.execute("SELECT name_zh, name_en, amount FROM fixed_costs ORDER BY id")
        ]
        recs = [
            dict(r)
            for r in self.conn.execute(
                "SELECT id, client_zh, client_en, project_zh, project_en, amount, due_date, status, risk FROM receivables ORDER BY due_date"
            )
        ]
        return {
            "as_of": meta.get("as_of", "2027-01-01"),
            "opening_cash": float(meta.get("opening_cash", 0)),
            "safety_reserve": float(meta.get("safety_reserve", 0)),
            "monthly_fixed_costs": costs,
            "receivables": recs,
        }

    def log_agent_run(
        self,
        case_name: str,
        quote_std_rmb: float,
        risk_score: int,
        verdict: str,
        payload: dict[str, Any],
    ) -> int:
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        cur = self.conn.execute(
            """
            INSERT INTO agent_runs (run_at, case_name, quote_std_rmb, risk_score, verdict, payload_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (now, case_name, float(quote_std_rmb), int(risk_score), verdict, json.dumps(payload, ensure_ascii=False)),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def list_agent_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, run_at, case_name, quote_std_rmb, risk_score, verdict FROM agent_runs ORDER BY id DESC LIMIT ?",
            (int(limit),),
        )
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.conn.close()
