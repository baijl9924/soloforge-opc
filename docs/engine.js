// Client-side JS mirror of src/soloforge/*.py (parity-verified by tests/test_js_parity.py).
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.SoloForgeEngine = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const DELIVERABLE_RULES = [
    ["D01", "需求梳理与架构设计", "Discovery & Architecture", ".*", 1.0, 1.5, 3.0, true],
    ["D02", "文档解析与向量化管线", "Document Parsing & Vector Pipeline", "PDF|Word|Excel|解析|入库|向量|RAG|vector|parsing|manual", 2.0, 3.5, 6.0, true],
    ["D03", "检索问答与引用溯源", "Retrieval QA & Citations", "检索|问答|引用|溯源|RAG|citation|QA|知识库|knowledge base", 2.0, 3.0, 5.5, true],
    ["D04", "权限隔离与管理后台", "RBAC & Admin Console", "RBAC|权限|后台|日志|审计|admin|audit|多租户|tenant|看板|dashboard", 2.0, 3.5, 6.0, true],
    ["D05", "多语言与多币种结算", "Localization & Multi-Currency Checkout", "多语言|英/德/法|localization|Stripe|PayPal|微信支付|结算|checkout|payment|billing", 2.0, 3.5, 6.0, true],
    ["D06", "SEO/营销与消息触达", "SEO, Email & Notifications", "SEO|邮件|营销|短信|订阅消息|通知|push|email|notification|webhook", 1.0, 2.0, 3.5, false],
    ["D07", "移动端/小程序核心流程", "Mini Program / Mobile Core Flows", "小程序|H5|预约|核销|课程|排班|扫码|booking|mobile|Mini Program", 2.5, 4.0, 7.0, true],
    ["D08", "边缘模型量化与性能调优", "Edge Model Quantization & Tuning", "YOLOv8|ONNX|量化|RK3588|FPS|视觉|算法|vision|quantization|edge", 3.0, 5.0, 9.0, true],
    ["D09", "固件通信与协议对接", "Firmware Protocol & Host Bridge", "固件|串口|MQTT|协议|上位机|标定|firmware|UART|protocol|hardware", 2.0, 3.5, 6.5, true],
    ["D10", "报表/数据导出与可视化", "Reporting, Export & Analytics", "报表|导出|Excel|统计|提成|大屏|图表|可视化|analytics|export|report", 1.5, 2.5, 4.0, false],
    ["D11", "第三方系统/IM 集成", "Third-Party IM / Bot Integration", "企业微信|飞书|机器人|bot|Feishu|WeCom|API\\s*对接|OCR|转写|integration", 1.5, 2.5, 4.5, false],
    ["D12", "部署交付、测试与操作文档", "Deployment, Testing & Handover Docs", "Docker|部署|上线|手册|文档|源码|培训|deploy|manual|docs|handover", 1.0, 2.0, 3.5, true]
  ];

  const SCOPE_TRAP_RULES = [
    ["T01", "未定边界的历史数据免费清洗", "Unbounded Legacy Data Cleaning", "免费.{0,12}(?:清洗|洗|搬运)|历史.{0,12}(?:500|1000|2000).{0,10}(?:PDF|单据|SKU)|clean \\d+ legacy|migrate \\d+ competitor", 0.12],
    ["T02", "模糊的后续新增模块承诺", "Open-Ended Future Modules", "顺便|再看情况|可能还要|后面.*加个|maybe add|later.*module|second chip", 0.10],
    ["T03", "长期/永久免费维护预期", "Free Long-Term Maintenance Expectation", "长期免费维护|永久免费|质保两年|免费改版|free long-term maintenance|2-year free", 0.10],
    ["T04", "无样机/无素材前置条件", "Missing Samples or Source Assets", "先不给样机|without providing hardware|搬运竞品|素材也做掉|ad creatives", 0.08],
    ["T05", "紧迫上线档期风险", "Compressed Go-Live Deadline", "赶黑五|下个月.*上线|尽快上线|before Black Friday|urgent deadline", 0.08],
    ["T06", "隐性免费营销/裂变附加项", "Unpriced Growth / Referral Add-on", "免费送个.*分销|裂变|referral feature|viral", 0.07]
  ];

  const TAX_PROFILES = [
    {
      id: "sole_1pct",
      name_zh: "个体户/小规模（1% 普票）",
      name_en: "Sole Prop / Small-Scale (1% VAT)",
      vat_rate: 0.01,
      surcharge_ratio: 0.06,
      income_tax_rate: 0.015,
      note_zh: "常见小规模/个体户减按 1% 口径，附加税减半估算，个税按核定 1.5% 测算。",
      note_en: "Illustrative 1% VAT small-scale rate with halved surcharges and ~1.5% estimated income tax."
    },
    {
      id: "small_3pct",
      name_zh: "小规模纳税人（3% 征收率）",
      name_en: "Small-Scale Taxpayer (3% VAT)",
      vat_rate: 0.03,
      surcharge_ratio: 0.06,
      income_tax_rate: 0.025,
      note_zh: "按法定 3% 征收率测算，不含免税额度抵扣，用于保守报价评估。",
      note_en: "Conservative 3% statutory VAT rate excluding quarterly exemption thresholds."
    },
    {
      id: "general_6pct",
      name_zh: "一般纳税人（6% 现代服务专票）",
      name_en: "General Taxpayer (6% Special VAT)",
      vat_rate: 0.06,
      surcharge_ratio: 0.12,
      income_tax_rate: 0.05,
      note_zh: "客户要求 6% 专票时，不含税收入 = 含税价 / 1.06，附加税按 12% 估算。",
      note_en: "6% special VAT invoice for enterprise clients; net revenue = gross / 1.06."
    }
  ];

  function round2(v) {
    return Math.round((v + 1e-12) * 100) / 100;
  }

  function roundRmb(v) {
    return Math.round(v / 100) * 100;
  }

  function computeTaxBreakdown(grossRmb, directCost) {
    const gross = Math.max(0, Number(grossRmb) || 0);
    const cost = Math.max(0, Number(directCost) || 0);
    return TAX_PROFILES.map(function (p) {
      const netOfVat = gross / (1 + p.vat_rate);
      const vat = gross - netOfVat;
      const surcharge = vat * p.surcharge_ratio;
      const incomeTax = Math.max(0, netOfVat - cost) * p.income_tax_rate;
      const takeHome = netOfVat - surcharge - cost - incomeTax;
      const marginPct = gross > 0 ? (takeHome / gross) * 100 : 0;
      return {
        id: p.id,
        name_zh: p.name_zh,
        name_en: p.name_en,
        vat_rate: p.vat_rate,
        gross_rmb: round2(gross),
        net_of_vat_rmb: round2(netOfVat),
        vat_rmb: round2(vat),
        surcharge_rmb: round2(surcharge),
        direct_cost_rmb: round2(cost),
        income_tax_est_rmb: round2(incomeTax),
        take_home_rmb: round2(takeHome),
        net_margin_pct: round2(marginPct),
        note_zh: p.note_zh,
        note_en: p.note_en
      };
    });
  }

  function parseAndQuote(rfpText, dayRate, directCost) {
    const text = String(rfpText || "").trim();
    const rate = Math.max(300, Number(dayRate) || 1500);
    const cost = Math.max(0, Number(directCost) || 0);

    const deliverables = [];
    for (const r of DELIVERABLE_RULES) {
      const [id, nameZh, nameEn, pattern, opt, likely, pess, core] = r;
      if (id === "D01" || new RegExp(pattern, "i").test(text)) {
        const expected = (opt + 4 * likely + pess) / 6;
        const sd = (pess - opt) / 6;
        deliverables.push({
          id,
          name_zh: nameZh,
          name_en: nameEn,
          core,
          optimistic: opt,
          likely,
          pessimistic: pess,
          expected: round2(expected),
          sd: round2(sd),
          variance: round2(sd * sd)
        });
      }
    }

    if (deliverables.length === 1) {
      const opt = 2.0, likely = 4.0, pess = 7.0;
      const exp = (opt + 4 * likely + pess) / 6;
      const sd = (pess - opt) / 6;
      deliverables.push({
        id: "D99",
        name_zh: "核心定制开发与联调",
        name_en: "Core Custom Implementation",
        core: true,
        optimistic: opt,
        likely,
        pessimistic: pess,
        expected: round2(exp),
        sd: round2(sd),
        variance: round2(sd * sd)
      });
    }

    const traps = [];
    let trapBuffer = 0;
    for (const t of SCOPE_TRAP_RULES) {
      const [id, nameZh, nameEn, pattern, ratio] = t;
      const m = text.match(new RegExp(pattern, "i"));
      if (m) {
        traps.push({
          id,
          name_zh: nameZh,
          name_en: nameEn,
          matched: m[0],
          buffer_pct: Math.round(ratio * 100)
        });
        trapBuffer += ratio;
      }
    }
    trapBuffer = Math.min(0.35, trapBuffer);

    const totalExpected = deliverables.reduce((a, d) => a + d.expected, 0);
    const totalVariance = deliverables.reduce((a, d) => a + d.variance, 0);
    const totalSd = Math.sqrt(totalVariance);
    const coreExpected = deliverables.filter((d) => d.core).reduce((a, d) => a + d.expected, 0);
    const p50 = totalExpected;
    const p85 = totalExpected + 1.04 * totalSd;
    const p95 = totalExpected + 1.65 * totalSd;

    let basicGross = roundRmb(coreExpected * rate * 0.95 + cost);
    let stdGross = roundRmb(p85 * rate * (1 + trapBuffer) + cost);
    let flagshipGross = roundRmb(p95 * rate * 1.22 * (1 + trapBuffer + 0.08) + cost);
    if (stdGross <= basicGross) stdGross = basicGross + 2000;
    if (flagshipGross <= stdGross) flagshipGross = stdGross + 4000;

    return {
      mode: "offline-deterministic",
      day_rate: rate,
      direct_cost: cost,
      deliverables,
      scope_traps: traps,
      trap_buffer_pct: Math.round(trapBuffer * 100),
      pert: {
        expected_days: round2(totalExpected),
        core_days: round2(coreExpected),
        sd_days: round2(totalSd),
        variance: round2(totalVariance),
        p50_days: round2(p50),
        p85_days: round2(p85),
        p95_days: round2(p95)
      },
      tiers: [
        {
          id: "basic",
          name_zh: "基础版 · 核心 MVP",
          name_en: "Basic · Core MVP",
          days: round2(coreExpected),
          confidence: "P50 (core)",
          gross_rmb: basicGross,
          scope_zh: "仅包含核心功能与基础部署文档，不含增值模块与免费历史数据清洗，含 1 轮修改与 30 天缺陷修复。",
          scope_en: "Core deliverables and deployment docs only; 1 revision round and 30-day bug warranty.",
          tax_comparison: computeTaxBreakdown(basicGross, cost)
        },
        {
          id: "standard",
          name_zh: "标准版 · 风控缓冲",
          name_en: "Standard · Buffered",
          days: round2(p85),
          confidence: "P85",
          gross_rmb: stdGross,
          scope_zh: "完整需求清单 + PERT P85 工期缓冲 + 范围蔓延保护金，含 2 轮集中修改与 90 天缺陷修复。",
          scope_en: "Full scope with P85 PERT buffer and scope-trap reserve; 2 revision rounds and 90-day warranty.",
          tax_comparison: computeTaxBreakdown(stdGross, cost)
        },
        {
          id: "flagship",
          name_zh: "旗舰版 · 全托管 SLA",
          name_en: "Flagship · Full SLA",
          days: round2(p95),
          confidence: "P95",
          gross_rmb: flagshipGross,
          scope_zh: "完整交付 + 自动化回归测试 + 源码级技术交接 + 6 个月优先响应 SLA。",
          scope_en: "Full scope, automated regression tests, architecture handover, and 6-month priority SLA.",
          tax_comparison: computeTaxBreakdown(flagshipGross, cost)
        }
      ],
      llm_note: null
    };
  }

  function quoteToMarkdown(quote, title) {
    const t = title || "独行工坊 SoloForge 报价单";
    const lines = [
      "# " + t,
      "",
      "模式：`" + quote.mode + "` | 标准人天单价：¥" + quote.day_rate.toLocaleString() + " | 预估直接成本：¥" + quote.direct_cost.toLocaleString(),
      "",
      "## 一、PERT 三点工期拆解",
      "",
      "| 编号 | 交付模块 | 核心 | O (乐观) | M (最可能) | P (悲观) | E (期望) | SD |",
      "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"
    ];
    for (const d of quote.deliverables) {
      lines.push("| " + d.id + " | " + d.name_zh + " | " + (d.core ? "是" : "可选") + " | " + d.optimistic + " | " + d.likely + " | " + d.pessimistic + " | " + d.expected + " | " + d.sd + " |");
    }
    const p = quote.pert;
    lines.push("", "合计期望工期：" + p.expected_days + " 人天 | 组合标准差：" + p.sd_days + " | P85：" + p.p85_days + " 人天 | P95：" + p.p95_days + " 人天", "");
    lines.push("## 二、三档含税报价方案", "", "| 方案 | 置信度 | 估算人天 | 含税报价 (RMB) | 1%普票预估净到手 | 6%专票预估净到手 |", "| --- | --- | ---: | ---: | ---: | ---: |");
    for (const tier of quote.tiers) {
      lines.push("| " + tier.name_zh + " | " + tier.confidence + " | " + tier.days + " | ¥" + tier.gross_rmb.toLocaleString() + " | ¥" + tier.tax_comparison[0].take_home_rmb.toFixed(2) + " | ¥" + tier.tax_comparison[2].take_home_rmb.toFixed(2) + " |");
    }
    if (quote.scope_traps.length) {
      lines.push("", "## 三、识别到的范围蔓延隐患", "");
      for (const trap of quote.scope_traps) {
        lines.push("- " + trap.id + " " + trap.name_zh + "（命中：`" + trap.matched + "`，建议缓冲 +" + trap.buffer_pct + "%）");
      }
    }
    return lines.join("\n") + "\n";
  }

  function quoteToCsv(quote) {
    const rows = [["ID", "Deliverable_ZH", "Deliverable_EN", "Core", "Optimistic", "Likely", "Pessimistic", "Expected", "SD"]];
    for (const d of quote.deliverables) {
      rows.push([d.id, d.name_zh, d.name_en, d.core ? "True" : "False", d.optimistic, d.likely, d.pessimistic, d.expected, d.sd]);
    }
    return rows.map((r) => r.map((v) => {
      const s = String(v);
      return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    }).join(",")).join("\n") + "\n";
  }

  function buildSafeMilestones(totalRmb) {
    const total = Math.max(0, Number(totalRmb) || 0);
    const m1 = round2(total * 0.30);
    const m2 = round2(total * 0.40);
    const m3 = round2(total - m1 - m2);
    return [
      {
        stage: "M1", pct: 30, amount_rmb: m1,
        title_zh: "签约启动款", title_en: "Kickoff Deposit",
        trigger_zh: "合同签署且锁定排期后 3 个工作日内", trigger_en: "Within 3 business days of signing",
        gate_zh: "到账后启动开发，首付款原则上不予退还", gate_en: "Work begins on cleared deposit; non-refundable"
      },
      {
        stage: "M2", pct: 40, amount_rmb: m2,
        title_zh: "测试环境演示款", title_en: "Staging Demo Milestone",
        trigger_zh: "核心模块上线测试环境并完成联调演示", trigger_en: "Core workflow demo live on staging environment",
        gate_zh: "仅开放测试环境访问，暂不移交生产源码", gate_en: "Staging access only; production source withheld"
      },
      {
        stage: "M3", pct: 30, amount_rmb: m3,
        title_zh: "验收交付尾款", title_en: "Final Acceptance Settlement",
        trigger_zh: "按清单 5 个工作日内完成验收（超时默示通过）", trigger_en: "Checklist sign-off within 5 business days (or deemed accepted)",
        gate_zh: "款项全额结清当日移交生产源码、文档与知识产权", gate_en: "IP & full source transferred immediately upon cleared final payment"
      }
    ];
  }

  function auditContract(contractText, rules, totalRmb) {
    const text = String(contractText || "").trim();
    const list = Array.isArray(rules) ? rules : [];
    const findings = [];
    let penalty = 0;

    for (const rule of list) {
      const re = new RegExp(rule.pattern, "is");
      const m = text.match(re);
      if (m) {
        const idx = m.index || 0;
        const start = Math.max(0, idx - 10);
        const end = Math.min(text.length, idx + m[0].length + 10);
        findings.push({
          id: rule.id,
          severity: rule.severity,
          weight: rule.weight,
          title_zh: rule.title_zh,
          title_en: rule.title_en,
          category_zh: rule.category_zh,
          category_en: rule.category_en,
          matched: m[0],
          start: idx,
          end: idx + m[0].length,
          snippet: text.slice(start, end).replace(/\n/g, " ").trim(),
          risk_zh: rule.risk_zh,
          risk_en: rule.risk_en,
          fix_zh: rule.fix_zh,
          fix_en: rule.fix_en
        });
        penalty += Number(rule.weight) || 0;
      }
    }

    const hasRl14 = findings.some((f) => f.id === "RL14");
    if (!hasRl14 && text) {
      const hasMoney = /元|RMB|¥|合同额|费用|付款/i.test(text);
      const hasSpecificVat = /1%|3%|6%|专票|普票|普通发票|专用发票|VAT/i.test(text);
      if (hasMoney && /发票|税率|另行商议|增值税/i.test(text) && !hasSpecificVat) {
        const rl14 = list.find((r) => r.id === "RL14");
        if (rl14) {
          findings.push({
            id: rl14.id,
            severity: rl14.severity,
            weight: rl14.weight,
            title_zh: rl14.title_zh,
            title_en: rl14.title_en,
            category_zh: rl14.category_zh,
            category_en: rl14.category_en,
            matched: "税率/开票类型未明确",
            start: -1,
            end: -1,
            snippet: "合同提及发票/税率，但未明确 1%/3% 普票或 6% 专票",
            risk_zh: rl14.risk_zh,
            risk_en: rl14.risk_en,
            fix_zh: rl14.fix_zh,
            fix_en: rl14.fix_en
          });
          penalty += Number(rl14.weight) || 0;
        }
      }
    }

    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    findings.sort((a, b) => (order[a.severity] - order[b.severity]) || a.id.localeCompare(b.id));

    const riskScore = Math.min(100, penalty);
    let riskLevel = "low";
    let verdictZh = "条款基本健康：未触发重大红线，建议签前复核附件验收清单。";
    let verdictEn = "Healthy draft: no major redlines triggered; double-check acceptance appendix.";
    if (riskScore >= 60 || findings.some((f) => f.severity === "critical")) {
      riskLevel = "high";
      verdictZh = "禁止直接签署：存在严重权责失衡条款，建议逐条替换后再推进。";
      verdictEn = "Do not sign as drafted: critical exposure clauses require redlining first.";
    } else if (riskScore >= 25 || findings.some((f) => f.severity === "high")) {
      riskLevel = "medium";
      verdictZh = "谨慎签署：建议补齐关键风控条款与 30/40/30 分期约定。";
      verdictEn = "Negotiate revisions: clarify high-risk clauses and lock 30/40/30 milestones.";
    }

    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    for (const f of findings) counts[f.severity] = (counts[f.severity] || 0) + 1;

    return {
      mode: "offline-deterministic",
      rules_checked: list.length,
      risk_score: riskScore,
      risk_level: riskLevel,
      verdict_zh: verdictZh,
      verdict_en: verdictEn,
      counts,
      findings,
      safe_milestones: buildSafeMilestones(totalRmb),
      llm_note: null
    };
  }

  // Bit-for-bit identical Mulberry32 PRNG matching Python Cashflow module
  class Mulberry32 {
    constructor(seed) {
      this.state = (seed === undefined ? 20270110 : seed) >>> 0;
    }
    nextFloat() {
      this.state = (this.state + 0x6D2B79F5) >>> 0;
      let t = this.state;
      t = Math.imul(t ^ (t >>> 15), t | 1) >>> 0;
      t = (t ^ ((t + (Math.imul(t ^ (t >>> 7), t | 61) >>> 0)) >>> 0)) >>> 0;
      const out = (t ^ (t >>> 14)) >>> 0;
      return out / 4294967296.0;
    }
    randint(low, high) {
      const span = high - low + 1;
      return low + Math.floor(this.nextFloat() * span);
    }
  }

  function parseIsoDateDays(iso) {
    const parts = String(iso).slice(0, 10).split("-").map(Number);
    return Math.floor(Date.UTC(parts[0], parts[1] - 1, parts[2]) / 86400000);
  }

  function addDaysIso(iso, delta) {
    const ms = parseIsoDateDays(iso) * 86400000 + delta * 86400000;
    return new Date(ms).toISOString().slice(0, 10);
  }

  function computeAgingBuckets(receivables, asOf) {
    const refDay = parseIsoDateDays(asOf);
    const buckets = {
      current: { amount: 0, count: 0 },
      d0_30: { amount: 0, count: 0 },
      d31_60: { amount: 0, count: 0 },
      d60_plus: { amount: 0, count: 0 }
    };
    const items = [];
    for (const rec of receivables) {
      if (rec.status === "paid") continue;
      const dueDay = parseIsoDateDays(rec.due_date);
      const daysOverdue = refDay - dueDay;
      const amt = Number(rec.amount) || 0;
      let bucket = "current";
      if (daysOverdue <= 0) bucket = "current";
      else if (daysOverdue <= 30) bucket = "d0_30";
      else if (daysOverdue <= 60) bucket = "d31_60";
      else bucket = "d60_plus";
      buckets[bucket].amount = round2(buckets[bucket].amount + amt);
      buckets[bucket].count += 1;
      items.push(Object.assign({}, rec, {
        days_overdue: Math.max(0, daysOverdue),
        days_from_now: dueDay - refDay,
        bucket
      }));
    }
    const total = round2(Object.values(buckets).reduce((s, b) => s + b.amount, 0));
    const overdue = round2(buckets.d0_30.amount + buckets.d31_60.amount + buckets.d60_plus.amount);
    return {
      as_of: String(asOf).slice(0, 10),
      total_receivables: total,
      overdue_receivables: overdue,
      buckets,
      items
    };
  }

  function percentile(sortedVals, pct) {
    if (!sortedVals.length) return 0;
    const idx = (sortedVals.length - 1) * pct;
    const lo = Math.floor(idx);
    const hi = Math.min(sortedVals.length - 1, lo + 1);
    const frac = idx - lo;
    return round2(sortedVals[lo] * (1 - frac) + sortedVals[hi] * frac);
  }

  function simulateCashflowRunway(ledger, opts) {
    const o = opts || {};
    const horizon = o.horizon_days || 90;
    const simulations = o.simulations || 400;
    const delayDays = o.delay_days || 0;
    const delayTarget = o.delay_target || "largest";
    const shockPct = Math.max(0, Number(o.expense_shock_pct) || 0);
    const seed = o.seed === undefined ? 20270110 : o.seed;

    const asOf = ledger.as_of;
    const openingCash = Number(ledger.opening_cash) || 0;
    const safetyReserve = Number(ledger.safety_reserve) || 0;
    const monthlyFixed = ledger.monthly_fixed_costs.reduce((s, c) => s + Number(c.amount || 0), 0);
    const dailyBurn = (monthlyFixed * (1 + shockPct)) / 30.0;

    const aging = computeAgingBuckets(ledger.receivables, asOf);
    const pending = aging.items.slice().sort((a, b) => Number(b.amount) - Number(a.amount));
    const targetIds = new Set();
    if (delayDays > 0 && pending.length) {
      if (delayTarget === "largest") targetIds.add(pending[0].id);
      else if (delayTarget === "top2") pending.slice(0, 2).forEach((r) => targetIds.add(r.id));
      else if (delayTarget === "all_overdue") pending.filter((r) => r.days_overdue > 0).forEach((r) => targetIds.add(r.id));
      else targetIds.add(delayTarget);
    }

    const rng = new Mulberry32(seed);
    const paths = Array.from({ length: horizon + 1 }, () => []);
    let belowReserveRuns = 0;
    let belowZeroRuns = 0;

    for (let s = 0; s < simulations; s++) {
      const inflows = new Float64Array(horizon + 1);
      for (const rec of pending) {
        let baseDay = rec.days_from_now;
        if (baseDay < 0) {
          baseDay = rec.risk === "high" ? 22 : (rec.risk === "medium" ? 12 : 6);
        }
        const highJitter = rec.risk === "high" ? 14 : (rec.risk === "medium" ? 9 : 5);
        const jitter = rng.randint(-4, highJitter);
        const extraDelay = targetIds.has(rec.id) ? delayDays : 0;
        const slipExtra = (rec.risk === "high" && rng.nextFloat() < 0.12) ? 35 : 0;
        const payDay = Math.max(1, baseDay + jitter + extraDelay + slipExtra);
        if (payDay <= horizon) inflows[payDay] += Number(rec.amount);
      }

      let bal = openingCash;
      let hitRes = bal < safetyReserve;
      let hitZero = bal < 0;
      paths[0].push(bal);
      for (let d = 1; d <= horizon; d++) {
        bal = bal + inflows[d] - dailyBurn;
        paths[d].push(bal);
        if (bal < safetyReserve) hitRes = true;
        if (bal < 0) hitZero = true;
      }
      if (hitRes) belowReserveRuns += 1;
      if (hitZero) belowZeroRuns += 1;
    }

    const p10Curve = [], p50Curve = [], p90Curve = [];
    let crunchDay = null, zeroDay = null;
    for (let d = 0; d <= horizon; d++) {
      const col = paths[d].slice().sort((a, b) => a - b);
      const p10 = percentile(col, 0.10);
      const p50 = percentile(col, 0.50);
      const p90 = percentile(col, 0.90);
      p10Curve.push(p10);
      p50Curve.push(p50);
      p90Curve.push(p90);
      if (crunchDay === null && p10 < safetyReserve) crunchDay = d;
      if (zeroDay === null && p10 < 0) zeroDay = d;
    }

    const minP10 = Math.min.apply(null, p10Curve);
    const minP50 = Math.min.apply(null, p50Curve);
    const crunchDate = crunchDay !== null ? addDaysIso(asOf, crunchDay) : null;
    const zeroDate = zeroDay !== null ? addDaysIso(asOf, zeroDay) : null;

    const actionsZh = [];
    const actionsEn = [];
    if (zeroDay !== null) {
      actionsZh.push("紧急预警：P10 情景将在第 " + zeroDay + " 天（" + zeroDate + "）跌破 0 元，立即暂停非刚性算力与订阅支出并催收逾期款。");
      actionsEn.push("Critical: P10 breaches RMB 0 on day " + zeroDay + " (" + zeroDate + "). Freeze discretionary spend and escalate overdue invoices.");
    } else if (crunchDay !== null) {
      actionsZh.push("现金缓冲预警：P10 情景将在第 " + crunchDay + " 天（" + crunchDate + "）低于安全线 ¥" + safetyReserve.toLocaleString() + "，建议提前收款或拆小阶段里程碑。");
      actionsEn.push("Buffer warning: P10 drops below reserve (RMB " + safetyReserve.toLocaleString() + ") on day " + crunchDay + " (" + crunchDate + "). Pull milestone collection forward.");
    }
    const aged30 = aging.buckets.d31_60.amount + aging.buckets.d60_plus.amount;
    if (aged30 > 0) {
      actionsZh.push("账龄超过 30 天的应收款合计 ¥" + aged30.toLocaleString() + "，发送书面付款提醒并暂缓新需求交付/源码移交。");
      actionsEn.push("RMB " + aged30.toLocaleString() + " is >30 days overdue. Send written dunning notice and pause extra scope/source handover.");
    }
    if (!actionsZh.length) {
      actionsZh.push("未来 90 天现金流处于安全区间，建议维持 30/40/30 收款纪律并保持 2-3 个月固定开支准备金。");
      actionsEn.push("90-day runway stays healthy. Maintain 30/40/30 milestone billing and 2-3 months of cash reserve.");
    }

    return {
      as_of: asOf,
      horizon_days: horizon,
      simulations,
      opening_cash: round2(openingCash),
      safety_reserve: round2(safetyReserve),
      monthly_fixed_cost: round2(monthlyFixed * (1 + shockPct)),
      daily_burn: round2(dailyBurn),
      delay_days: delayDays,
      delay_target: delayTarget,
      delayed_ids: Array.from(targetIds).sort(),
      aging,
      p10_curve: p10Curve,
      p50_curve: p50Curve,
      p90_curve: p90Curve,
      min_p10_balance: round2(minP10),
      min_p50_balance: round2(minP50),
      end_p50_balance: p50Curve[p50Curve.length - 1],
      crunch_day_p10: crunchDay,
      crunch_date_p10: crunchDate,
      zero_day_p10: zeroDay,
      zero_date_p10: zeroDate,
      prob_below_reserve: Math.round((belowReserveRuns / simulations) * 10000) / 10000,
      prob_below_zero: Math.round((belowZeroRuns / simulations) * 10000) / 10000,
      actions_zh: actionsZh,
      actions_en: actionsEn
    };
  }

  function runThreeAgentPipeline(caseName, rfpText, contractText, rules, ledger, opts) {
    const o = opts || {};
    const t0 = (typeof performance !== "undefined" ? performance.now() : Date.now());
    const quote = parseAndQuote(rfpText, o.day_rate || 1500, o.direct_cost || 2000);
    const stdTier = quote.tiers[1];
    const t1 = (typeof performance !== "undefined" ? performance.now() : Date.now());
    const audit = auditContract(contractText, rules, stdTier.gross_rmb);
    const t2 = (typeof performance !== "undefined" ? performance.now() : Date.now());

    const projLedger = JSON.parse(JSON.stringify(ledger));
    const offsets = [3, Math.max(14, Math.round(stdTier.days * 0.8)), Math.max(28, Math.round(stdTier.days * 1.4))];
    audit.safe_milestones.forEach((ms, idx) => {
      projLedger.receivables.push({
        id: "PROP-" + ms.stage,
        client_zh: caseName,
        client_en: caseName,
        project_zh: ms.title_zh,
        project_en: ms.title_en,
        amount: ms.amount_rmb,
        due_date: addDaysIso(ledger.as_of, offsets[idx]),
        status: "pending",
        risk: idx === 0 ? "low" : "medium"
      });
    });

    const stress = simulateCashflowRunway(projLedger, { horizon_days: 90, simulations: 240, delay_days: 30, delay_target: "largest" });
    const t3 = (typeof performance !== "undefined" ? performance.now() : Date.now());

    let verdict = "GO";
    let verdictZh = "放行：报价、合同条款与 90 天现金流压力测试均达标";
    let verdictEn = "GO: Quote, contract redlines, and 90-day runway stress test passed";
    if (audit.risk_level === "high") {
      verdict = "REDLINE_REQUIRED";
      verdictZh = "拦截：必须先修订严重合同红线后再签约";
      verdictEn = "HOLD: Revise critical contract redlines before signing";
    } else if (audit.risk_level === "medium") {
      verdict = "NEGOTIATE";
      verdictZh = "谈判修订：存在高风险商业条款，建议补充替换文案后签约";
      verdictEn = "NEGOTIATE: Revise high-risk terms using suggested redlines before signing";
    } else if (stress.zero_day_p10 !== null) {
      verdict = "CASHFLOW_CAUTION";
      verdictZh = "预警：合同可控，但大客户延期 30 天将击穿现金零点，须提高首付比例";
      verdictEn = "CAUTION: Raise upfront deposit; 30-day delay breaches zero cash";
    }

    return {
      case_name: caseName,
      verdict,
      verdict_zh: verdictZh,
      verdict_en: verdictEn,
      elapsed_ms: round2(t3 - t0),
      agents: [
        {
          role_zh: "商务报价 Agent",
          role_en: "Commercial Quoter Agent",
          elapsed_ms: round2(t1 - t0),
          output_zh: "识别 " + quote.deliverables.length + " 个模块、" + quote.scope_traps.length + " 个范围隐患；标准含税报价 ¥" + stdTier.gross_rmb.toLocaleString() + "（P85 " + stdTier.days + " 人天）",
          output_en: quote.deliverables.length + " modules, " + quote.scope_traps.length + " traps; Standard quote RMB " + stdTier.gross_rmb.toLocaleString() + " (P85 " + stdTier.days + "d)"
        },
        {
          role_zh: "法务审校 Agent",
          role_en: "Legal Auditor Agent",
          elapsed_ms: round2(t2 - t1),
          output_zh: "扫描 14 类红线命中 " + audit.findings.length + " 项，风险评分 " + audit.risk_score + "/100；已生成 30/40/30 安全里程碑",
          output_en: "Scanned 14 redlines, " + audit.findings.length + " flagged, risk " + audit.risk_score + "/100; 30/40/30 milestones generated"
        },
        {
          role_zh: "财务交付 Agent",
          role_en: "Finance Runway Agent",
          elapsed_ms: round2(t3 - t2),
          output_zh: "纳入新单压测（大客户+30天）：最低 P10 余额 ¥" + stress.min_p10_balance.toLocaleString() + "，低于安全线概率 " + Math.round(stress.prob_below_reserve * 1000) / 10 + "%",
          output_en: "Stressed (+30d delay): min P10 RMB " + stress.min_p10_balance.toLocaleString() + ", reserve breach prob " + Math.round(stress.prob_below_reserve * 1000) / 10 + "%"
        }
      ],
      quote,
      audit,
      stress
    };
  }

  return {
    computeTaxBreakdown,
    parseAndQuote,
    quoteToMarkdown,
    quoteToCsv,
    buildSafeMilestones,
    auditContract,
    computeAgingBuckets,
    simulateCashflowRunway,
    runThreeAgentPipeline,
    Mulberry32
  };
});
