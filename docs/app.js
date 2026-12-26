(function () {
  "use strict";

  const DATA = window.SOLOFORGE_DATA;
  const ENGINE = window.SoloForgeEngine;
  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = {
    lang: "zh",
    scenarioId: DATA.presets.scenarios[0].id,
    ledger: JSON.parse(JSON.stringify(DATA.presets.default_ledger)),
    delayDays: 0,
    delayTarget: "largest",
    expenseShockPct: 0,
    lastQuote: null,
    lastAudit: null,
    lastRunway: null,
    lastBaselineRunway: null
  };

  const I18N = {
    zh: {
      skip: "跳转到主内容",
      brandTitle: "独行工坊 SoloForge",
      brandBadge: "OPC 工作台 v1.0",
      brandSub: "一人公司 AI 商业运营工作台：PERT 智能报价、14 类合同红线体检、90 天现金流跑道压测与三 Agent 联合审批",
      enginePill: "离线引擎就绪 · 100% 浏览器本地运算",
      runPipelineBtn: "运行三 Agent 联合审批",
      kpiQuoteLabel: "当前标准含税报价 (P85)",
      kpiRiskLabel: "合同红线风险评分",
      kpiCashLabel: "压测最低现金 (P10)",
      kpiBenchLabel: "12 组基准红线检出率",
      closeBtn: "收起",
      tabQuote: "商机与 PERT 报价",
      tabAudit: "合同红线体检",
      tabCashflow: "90 天现金流压测",
      tabBench: "效能基准与架构",
      quoteInputTitle: "客户需求拆解（RFP / 微信简报）",
      quoteInputDesc: "选择真实 OPC 场景或直接粘贴客户需求，实时生成 PERT 三点工期与含税报价。",
      rfpLabel: "客户需求原文",
      dayRateLabel: "标准人天单价 (RMB)",
      directCostLabel: "直接云/API/外包成本 (RMB)",
      exportMd: "导出 Markdown 报价单",
      exportCsv: "导出 CSV 工期表",
      tierTitle: "三档含税报价方案",
      taxTitle: "中国财税口径净到手对比（基于标准版）",
      taxDesc: "对比个体户/小规模 1% 普票、3% 征收率与一般纳税人 6% 专票，避免客户临时索要专票吃掉利润。",
      taxCaption: "税率与净到手测算明细（估算口径，以当地税务机关核定为准）",
      pertTableTitle: "PERT 三点工期拆解明细",
      pertTableDesc: "期望工期 E = (O + 4M + P) / 6；单模块标准差 SD = (P - O) / 6；总标准差按独立工作流方差和开方。",
      pertCaption: "交付模块与工期方差表",
      auditInputTitle: "合同红线实时体检（14 类风险规则）",
      auditInputDesc: "粘贴中文或英文外包合同片段，自动高亮陷阱条款并生成可复制的替换文本。",
      contractLabel: "合同原文片段",
      highlightLabel: "命中高亮预览",
      auditScoreTitle: "风险评估与修改建议",
      milestoneTitle: "建议 30 / 40 / 30 安全分期付款方案",
      cfControlTitle: "回款压力测试参数",
      cfControlDesc: "使用与 Python 后端一致的 Mulberry32 确定性蒙特卡洛引擎（400 条路径），实时测算断流日。",
      cfPresetBase: "基准情景",
      cfPreset30: "大客户延期 30 天",
      cfPreset45: "双客户延期 45 天",
      cfPreset60: "逾期+60天且成本+25%",
      cfOpening: "当前可用现金 (RMB)",
      cfReserve: "安全现金红线 (RMB)",
      targetLargest: "最大金额应收款",
      targetTop2: "前两大客户",
      targetOverdue: "全部已逾期款",
      cfChartTitle: "90 天现金流蒙特卡洛置信区间（P10 / P50 / P90）",
      agingTitle: "应收账龄分布与台账明细",
      agingDesc: "点击“标记已回款”可立即观察对 90 天现金跑道的影响。",
      resetLedger: "重置示例台账",
      arCaption: "在途应收款清单（基准日期：2027-01-01）",
      archTitle: "三 Agent 协同与双模引擎架构",
      archDesc: "离线确定性引擎保障 100% 稳定可用；配置兼容 Key 后可无感切换 Qwen/DeepSeek 增强建议。",
      benchChartTitle: "12 组用例单案处理耗时分布（ms）",
      benchTableTitle: "12 组一人公司效能基准明细",
      benchTableDesc: "可复现回归测试集：本地运行 python -m soloforge bench 可输出相同校验结果。",
      benchCaption: "红线 Recall / Precision 与范围隐患捕获明细",
      footerNote: "独行工坊 SoloForge · MIT 开源 · 面向中国一人公司（OPC）与独立开发者的本地优先运营工作台。",
      footerProposal: "参赛方案书",
      copyFix: "复制修改条款",
      copied: "已复制到剪贴板",
      exportedMd: "已下载 Markdown 报价单",
      exportedCsv: "已下载 CSV 工期表",
      markPaid: "标记已回款",
      paidTag: "已回款",
      noTraps: "未命中明显范围蔓延表述，仍建议在附件中锁定功能边界与 2 轮修改上限。",
      noFindings: "未命中 14 类高风险红线条款，仍建议签前确认验收清单与开票税率。",
      recommended: "推荐",
      coreYes: "核心",
      coreOpt: "可选"
    },
    en: {
      skip: "Skip to main content",
      brandTitle: "SoloForge 独行工坊",
      brandBadge: "OPC Workbench v1.0",
      brandSub: "One-Person Company AI Ops Workbench: PERT quoting, 14-redline contract audit, 90-day cashflow runway, and 3-agent approval",
      enginePill: "Offline Engine Ready · 100% Local",
      runPipelineBtn: "Run 3-Agent Review",
      kpiQuoteLabel: "Standard Tax-Incl. Quote (P85)",
      kpiRiskLabel: "Contract Risk Score",
      kpiCashLabel: "Stressed Min Cash (P10)",
      kpiBenchLabel: "12-Case Redline Recall",
      closeBtn: "Hide",
      tabQuote: "Quoting & PERT",
      tabAudit: "Contract Audit",
      tabCashflow: "90d Cashflow",
      tabBench: "Benchmark & Arch",
      quoteInputTitle: "Client RFP Breakdown",
      quoteInputDesc: "Pick a real OPC scenario or paste any client brief to generate PERT estimates and RMB quotes.",
      rfpLabel: "Client Brief / RFP Text",
      dayRateLabel: "Standard Day Rate (RMB)",
      directCostLabel: "Direct Cloud/API/Vendor Cost (RMB)",
      exportMd: "Export Markdown Quote",
      exportCsv: "Export CSV Schedule",
      tierTitle: "Three-Tier Quotation",
      taxTitle: "China Tax-Aware Net Margin (Standard Tier)",
      taxDesc: "Compare 1% small-scale VAT, 3% statutory rate, and 6% special VAT invoices before locking prices.",
      taxCaption: "Illustrative tax & net take-home comparison (confirm exact rules with local tax authority)",
      pertTableTitle: "PERT Three-Point Estimate Breakdown",
      pertTableDesc: "E = (O + 4M + P) / 6; SD = (P - O) / 6; combined SD via root sum of variances.",
      pertCaption: "Deliverables & variance schedule",
      auditInputTitle: "Contract Redline Audit (14 Rules)",
      auditInputDesc: "Paste Chinese or English outsourcing contract clauses to highlight traps and copy replacement text.",
      contractLabel: "Contract Draft Excerpt",
      highlightLabel: "Highlighted Clauses",
      auditScoreTitle: "Risk Score & Redline Fixes",
      milestoneTitle: "Recommended 30 / 40 / 30 Safe Milestones",
      cfControlTitle: "Collection Stress Controls",
      cfControlDesc: "Deterministic Mulberry32 Monte Carlo (400 paths) matching the Python backend bit-for-bit.",
      cfPresetBase: "Baseline",
      cfPreset30: "Largest +30d Delay",
      cfPreset45: "Top 2 +45d Delay",
      cfPreset60: "Overdue +60d & +25% Cost",
      cfOpening: "Opening Cash (RMB)",
      cfReserve: "Safety Reserve Line (RMB)",
      targetLargest: "Largest Receivable",
      targetTop2: "Top 2 Clients",
      targetOverdue: "All Overdue",
      cfChartTitle: "90-Day Cashflow Monte Carlo Fan (P10 / P50 / P90)",
      agingTitle: "Receivables Aging & Ledger",
      agingDesc: "Click Mark Paid to see the immediate impact on the 90-day runway.",
      resetLedger: "Reset Sample Ledger",
      arCaption: "Active Receivables Ledger (As of 2027-01-01)",
      archTitle: "3-Agent & Dual-Mode Architecture",
      archDesc: "Deterministic local engine guarantees reliability; add an OpenAI-compatible key for Qwen/DeepSeek notes.",
      benchChartTitle: "12-Case Pipeline Latency (ms)",
      benchTableTitle: "12-Case OPC Efficiency Benchmark",
      benchTableDesc: "Reproducible locally via `python -m soloforge bench`.",
      benchCaption: "Redline recall/precision & scope-trap capture",
      footerNote: "SoloForge · MIT Open Source · Local-first operations workbench for one-person companies (OPC).",
      footerProposal: "Proposal (CN)",
      copyFix: "Copy Replacement",
      copied: "Copied to clipboard",
      exportedMd: "Markdown quote downloaded",
      exportedCsv: "CSV schedule downloaded",
      markPaid: "Mark Paid",
      paidTag: "Paid",
      noTraps: "No obvious scope-creep phrasing detected; still cap revisions at 2 rounds in writing.",
      noFindings: "No high-risk redlines matched among the 14 rules; verify acceptance appendix and invoice type.",
      recommended: "Best Fit",
      coreYes: "Core",
      coreOpt: "Opt"
    }
  };

  function tr(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.zh[key] || key;
  }

  function pick(obj, base) {
    return state.lang === "en" ? (obj[base + "_en"] || obj[base + "_zh"]) : obj[base + "_zh"];
  }

  function fmtRmb(val) {
    const n = Number(val) || 0;
    const sign = n < 0 ? "-" : "";
    return sign + "¥" + Math.abs(Math.round(n)).toLocaleString("en-US");
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "className") node.className = v;
        else if (k === "text") node.textContent = v;
        else if (k === "onClick") node.addEventListener("click", v);
        else node.setAttribute(k, v === true ? "" : String(v));
      }
    }
    for (const c of children) {
      if (c === null || c === undefined || c === false) continue;
      if (typeof c === "string" || typeof c === "number") node.appendChild(document.createTextNode(String(c)));
      else node.appendChild(c);
    }
    return node;
  }

  function svgEl(tag, attrs, ...children) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v !== null && v !== undefined) node.setAttribute(k, String(v));
      }
    }
    for (const c of children) {
      if (c) node.appendChild(c);
    }
    return node;
  }

  let toastTimer = null;
  function showToast(msg) {
    const toast = document.getElementById("toast");
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2400);
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = el("a", { href: url, download: filename });
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 500);
  }

  function applyStaticI18n() {
    document.documentElement.lang = state.lang === "en" ? "en" : "zh-CN";
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = tr(node.getAttribute("data-i18n"));
    });
    document.getElementById("btn-lang-toggle").textContent = state.lang === "zh" ? "EN" : "中文";
  }

  function selectScenario(id, loadTexts) {
    state.scenarioId = id;
    const sc = DATA.presets.scenarios.find((s) => s.id === id) || DATA.presets.scenarios[0];
    if (loadTexts !== false) {
      document.getElementById("rfp-input").value = pick(sc, "rfp");
      document.getElementById("contract-input").value = pick(sc, "contract");
      document.getElementById("day-rate-input").value = sc.day_rate;
      document.getElementById("direct-cost-input").value = sc.direct_cost;
    }
    renderScenarioChips();
    updateAll();
  }

  function renderScenarioChips() {
    const qBox = document.getElementById("scenario-chips");
    const aBox = document.getElementById("audit-scenario-chips");
    qBox.replaceChildren();
    aBox.replaceChildren();
    for (const sc of DATA.presets.scenarios) {
      const active = sc.id === state.scenarioId;
      qBox.appendChild(el("button", {
        type: "button",
        className: "btn-chip" + (active ? " active" : ""),
        "aria-pressed": active ? "true" : "false",
        text: pick(sc, "name"),
        onClick: () => selectScenario(sc.id, true)
      }));
      aBox.appendChild(el("button", {
        type: "button",
        className: "btn-chip" + (active ? " active" : ""),
        "aria-pressed": active ? "true" : "false",
        text: pick(sc, "name"),
        onClick: () => selectScenario(sc.id, true)
      }));
    }
    const cur = DATA.presets.scenarios.find((s) => s.id === state.scenarioId);
    document.getElementById("scenario-indicator").textContent = cur
      ? (state.lang === "zh" ? "当前场景：" + cur.name_zh : "Scenario: " + cur.name_en)
      : "";
  }

  function renderQuoting() {
    const rfp = document.getElementById("rfp-input").value;
    const rate = Number(document.getElementById("day-rate-input").value) || 1500;
    const cost = Number(document.getElementById("direct-cost-input").value) || 0;
    const q = ENGINE.parseAndQuote(rfp, rate, cost);
    state.lastQuote = q;
    const std = q.tiers[1];

    document.getElementById("kpi-quote").textContent = fmtRmb(std.gross_rmb);
    document.getElementById("kpi-quote-meta").textContent = state.lang === "zh"
      ? `期望 ${q.pert.expected_days} 天 · P85 ${q.pert.p85_days} 天 · 隐患 ${q.scope_traps.length} 项`
      : `E ${q.pert.expected_days}d · P85 ${q.pert.p85_days}d · ${q.scope_traps.length} traps`;
    document.getElementById("badge-tab-quote").textContent = String(q.deliverables.length);
    document.getElementById("pert-summary-line").textContent = state.lang === "zh"
      ? `期望工期 ${q.pert.expected_days} 人天，组合标准差 ${q.pert.sd_days}，范围蔓延缓冲 +${q.trap_buffer_pct}%`
      : `Expected ${q.pert.expected_days}d, SD ${q.pert.sd_days}d, scope-trap reserve +${q.trap_buffer_pct}%`;

    // Traps
    const trapsBox = document.getElementById("scope-traps-box");
    trapsBox.replaceChildren();
    if (!q.scope_traps.length) {
      trapsBox.appendChild(el("div", { className: "callout callout-ok", text: tr("noTraps") }));
    } else {
      const list = el("div", { className: "trap-list" });
      list.appendChild(el("div", {
        className: "field-label",
        style: "margin:0;color:var(--warn);",
        text: state.lang === "zh"
          ? `检测到 ${q.scope_traps.length} 处范围蔓延隐患（建议总风险缓冲 +${q.trap_buffer_pct}%）`
          : `${q.scope_traps.length} Scope-Creep Traps Detected (+${q.trap_buffer_pct}% reserve)`
      }));
      for (const trap of q.scope_traps) {
        list.appendChild(el("div", { className: "trap-item" },
          el("span", {}, el("strong", { text: `${trap.id} ${pick(trap, "name")}` }), " · ", el("code", { className: "mono", text: trap.matched })),
          el("span", { className: "badge badge-high tabular", text: `+${trap.buffer_pct}%` })
        ));
      }
      trapsBox.appendChild(list);
    }

    // Tier cards
    const tiersEl = document.getElementById("tier-cards");
    tiersEl.replaceChildren();
    for (const t of q.tiers) {
      const isRec = t.id === "standard";
      const net1 = t.tax_comparison[0].take_home_rmb;
      tiersEl.appendChild(el("div", { className: "tier-card" + (isRec ? " recommended" : "") },
        el("div", { className: "tier-head" },
          el("span", { className: "tier-name", text: pick(t, "name") }),
          isRec ? el("span", { className: "badge badge-accent", text: tr("recommended") }) : el("span", { className: "badge badge-low", text: t.confidence })
        ),
        el("div", { className: "tier-price tabular", text: fmtRmb(t.gross_rmb) }),
        el("div", { className: "tier-meta tabular", text: state.lang === "zh" ? `${t.days} 人天 · 1%普票净到手 ${fmtRmb(net1)}` : `${t.days}d · 1% VAT net ${fmtRmb(net1)}` }),
        el("p", { className: "tier-scope", text: pick(t, "scope") })
      ));
    }

    // Tax table
    const tCols = state.lang === "zh"
      ? ["税率口径", "不含税收入", "增值税", "附加税费", "个税估算", "净到手额", "净利率"]
      : ["Tax Profile", "Ex-VAT Rev", "VAT", "Surcharges", "Est. Income Tax", "Take-Home", "Margin"];
    document.getElementById("tax-thead").replaceChildren(el("tr", {}, ...tCols.map((c, i) => el("th", { className: i > 0 ? "num" : "", text: c }))));
    const tBody = document.getElementById("tax-tbody");
    tBody.replaceChildren();
    for (const row of std.tax_comparison) {
      tBody.appendChild(el("tr", {},
        el("th", { scope: "row", text: pick(row, "name") }),
        el("td", { className: "num", "data-label": tCols[1], text: fmtRmb(row.net_of_vat_rmb) }),
        el("td", { className: "num", "data-label": tCols[2], text: fmtRmb(row.vat_rmb) }),
        el("td", { className: "num", "data-label": tCols[3], text: fmtRmb(row.surcharge_rmb) }),
        el("td", { className: "num", "data-label": tCols[4], text: fmtRmb(row.income_tax_est_rmb) }),
        el("td", { className: "num", "data-label": tCols[5] }, el("strong", { text: fmtRmb(row.take_home_rmb) })),
        el("td", { className: "num", "data-label": tCols[6], text: row.net_margin_pct.toFixed(1) + "%" })
      ));
    }

    // PERT table
    const pCols = state.lang === "zh"
      ? ["编号", "交付模块", "核心", "乐观 (O)", "最可能 (M)", "悲观 (P)", "期望 (E)", "标准差 (SD)"]
      : ["ID", "Deliverable", "Core", "Opt (O)", "Likely (M)", "Pess (P)", "Expected (E)", "SD"];
    document.getElementById("pert-thead").replaceChildren(el("tr", {}, ...pCols.map((c, i) => el("th", { className: i >= 3 ? "num" : "", text: c }))));
    const pBody = document.getElementById("pert-tbody");
    pBody.replaceChildren();
    for (const d of q.deliverables) {
      pBody.appendChild(el("tr", {},
        el("th", { scope: "row", className: "mono", text: d.id }),
        el("td", { "data-label": pCols[1], text: pick(d, "name") }),
        el("td", { "data-label": pCols[2] }, el("span", { className: "badge " + (d.core ? "badge-accent" : "badge-low"), text: d.core ? tr("coreYes") : tr("coreOpt") })),
        el("td", { className: "num", "data-label": pCols[3], text: d.optimistic.toFixed(1) }),
        el("td", { className: "num", "data-label": pCols[4], text: d.likely.toFixed(1) }),
        el("td", { className: "num", "data-label": pCols[5], text: d.pessimistic.toFixed(1) }),
        el("td", { className: "num", "data-label": pCols[6] }, el("strong", { text: d.expected.toFixed(2) })),
        el("td", { className: "num", "data-label": pCols[7], text: d.sd.toFixed(2) })
      ));
    }
  }

  function renderHighlightedContract(text, findings) {
    const container = document.getElementById("contract-highlight");
    container.replaceChildren();
    if (!text) return;
    const spans = findings
      .filter((f) => f.start >= 0 && f.end > f.start)
      .sort((a, b) => a.start - b.start);

    const merged = [];
    for (const s of spans) {
      if (!merged.length || s.start >= merged[merged.length - 1].end) {
        merged.push(s);
      }
    }

    let cursor = 0;
    for (const s of merged) {
      if (s.start > cursor) container.appendChild(document.createTextNode(text.slice(cursor, s.start)));
      container.appendChild(el("mark", {
        className: "hl-" + s.severity,
        title: `${s.id}: ${pick(s, "title")}`,
        text: text.slice(s.start, s.end)
      }));
      cursor = s.end;
    }
    if (cursor < text.length) container.appendChild(document.createTextNode(text.slice(cursor)));
  }

  function renderAudit() {
    const text = document.getElementById("contract-input").value;
    const total = state.lastQuote ? state.lastQuote.tiers[1].gross_rmb : 40000;
    const res = ENGINE.auditContract(text, DATA.redlines, total);
    state.lastAudit = res;

    document.getElementById("kpi-risk").textContent = `${res.risk_score} / 100`;
    document.getElementById("kpi-risk-meta").textContent = state.lang === "zh"
      ? `命中 ${res.findings.length} 项红线（严重 ${res.counts.critical} / 高 ${res.counts.high}）`
      : `${res.findings.length} flags (${res.counts.critical} critical / ${res.counts.high} high)`;
    document.getElementById("badge-tab-audit").textContent = String(res.findings.length);
    document.getElementById("audit-verdict-text").textContent = pick(res, "verdict");

    const color = res.risk_level === "high" ? "var(--danger)" : (res.risk_level === "medium" ? "var(--warn)" : "var(--ok)");
    const fill = document.getElementById("risk-fill");
    fill.style.width = res.risk_score + "%";
    fill.style.background = color;
    const scoreNum = document.getElementById("risk-score-num");
    scoreNum.textContent = `${res.risk_score}/100`;
    scoreNum.style.color = color;

    const countsEl = document.getElementById("audit-count-badges");
    countsEl.replaceChildren();
    const labels = state.lang === "zh"
      ? [["critical", "严重"], ["high", "高危"], ["medium", "中危"], ["low", "提示"]]
      : [["critical", "Crit"], ["high", "High"], ["medium", "Med"], ["low", "Low"]];
    for (const [sev, lbl] of labels) {
      if (res.counts[sev] > 0) {
        countsEl.appendChild(el("span", { className: "badge badge-" + sev, text: `${lbl} ${res.counts[sev]}` }));
      }
    }

    renderHighlightedContract(text, res.findings);

    const listEl = document.getElementById("finding-list");
    listEl.replaceChildren();
    if (!res.findings.length) {
      listEl.appendChild(el("div", { className: "callout callout-ok", text: tr("noFindings") }));
    } else {
      for (const f of res.findings) {
        const sevLabel = labels.find((x) => x[0] === f.severity)[1];
        const fixText = pick(f, "fix");
        listEl.appendChild(el("div", { className: "finding-card sev-" + f.severity },
          el("div", { className: "finding-head" },
            el("span", { className: "finding-title", text: `${f.id} · ${pick(f, "title")}` }),
            el("div", { style: "display:flex;gap:0.4rem;align-items:center;" },
              el("span", { className: "badge badge-" + f.severity, text: `${sevLabel} (-${f.weight})` }),
              el("button", {
                type: "button",
                className: "btn btn-sm",
                text: tr("copyFix"),
                onClick: () => {
                  if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(fixText).then(() => showToast(tr("copied"))).catch(() => showToast(tr("copied")));
                  } else {
                    showToast(tr("copied"));
                  }
                }
              })
            )
          ),
          el("p", { className: "finding-text" }, state.lang === "zh" ? "命中：" : "Matched: ", el("code", { className: "mono", text: f.matched })),
          el("p", { className: "finding-text", text: pick(f, "risk") }),
          el("p", { className: "finding-fix", text: fixText })
        ));
      }
    }

    // Safe 30/40/30 milestones
    document.getElementById("milestone-desc").textContent = state.lang === "zh"
      ? `按标准含税报价 ${fmtRmb(total)} 切分，全额结清前保留生产源码与知识产权转移权。`
      : `Split from Standard quote ${fmtRmb(total)}; production source & IP stay withheld until M3 clears.`;
    const msGrid = document.getElementById("milestone-grid");
    msGrid.replaceChildren();
    for (const ms of res.safe_milestones) {
      msGrid.appendChild(el("div", { className: "milestone-card" },
        el("div", { className: "milestone-stage" },
          el("span", { text: `${ms.stage} · ${pick(ms, "title")} (${ms.pct}%)` }),
          el("span", { className: "milestone-amt tabular", text: fmtRmb(ms.amount_rmb) })
        ),
        el("p", { className: "finding-text", text: pick(ms, "trigger") }),
        el("p", { className: "finding-fix", style: "margin-top:0.4rem;", text: pick(ms, "gate") })
      ));
    }
  }

  function renderRunwayChart(res, baseline) {
    const box = document.getElementById("cf-chart");
    box.replaceChildren();
    const W = 680, H = 290, padL = 62, padR = 18, padT = 18, padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const allVals = [].concat(res.p10_curve, res.p90_curve, baseline.p50_curve, [res.safety_reserve, 0]);
    const minV = Math.floor(Math.min.apply(null, allVals) / 10000) * 10000 - 5000;
    const maxV = Math.ceil(Math.max.apply(null, allVals) / 10000) * 10000 + 5000;
    const span = Math.max(10000, maxV - minV);
    const sx = (d) => padL + (d / res.horizon_days) * plotW;
    const sy = (v) => padT + ((maxV - v) / span) * plotH;

    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": tr("cfChartTitle") });

    // Gridlines
    const steps = 5;
    for (let i = 0; i <= steps; i++) {
      const val = minV + (span / steps) * i;
      const y = sy(val);
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#e4e9e4", "stroke-width": 1 }));
      const lbl = svgEl("text", { x: padL - 8, y: y + 4, "text-anchor": "end", fill: "#62736d", "font-size": 11 });
      lbl.textContent = (val / 10000).toFixed(1) + "万";
      if (state.lang === "en") lbl.textContent = "¥" + Math.round(val / 1000) + "k";
      svg.appendChild(lbl);
    }

    // X ticks
    for (const d of [0, 15, 30, 45, 60, 75, 90]) {
      const x = sx(d);
      const t = svgEl("text", { x, y: H - 10, "text-anchor": "middle", fill: "#62736d", "font-size": 11 });
      t.textContent = d === 0 ? "D0" : "D" + d;
      svg.appendChild(t);
    }

    // Zero line
    const y0 = sy(0);
    if (y0 >= padT && y0 <= H - padB) {
      svg.appendChild(svgEl("line", { x1: padL, y1: y0, x2: W - padR, y2: y0, stroke: "#b42318", "stroke-width": 1.3, "stroke-dasharray": "4 4" }));
    }

    // Safety reserve line
    const yRes = sy(res.safety_reserve);
    if (yRes >= padT && yRes <= H - padB) {
      svg.appendChild(svgEl("line", { x1: padL, y1: yRes, x2: W - padR, y2: yRes, stroke: "#b54708", "stroke-width": 1.4, "stroke-dasharray": "6 4" }));
      const rt = svgEl("text", { x: W - padR - 4, y: yRes - 5, "text-anchor": "end", fill: "#b54708", "font-size": 10.5, "font-weight": 600 });
      rt.textContent = (state.lang === "zh" ? "安全线 " : "Reserve ") + fmtRmb(res.safety_reserve);
      svg.appendChild(rt);
    }

    // P10-P90 fan polygon
    let polyPts = "";
    for (let d = 0; d <= res.horizon_days; d++) polyPts += `${sx(d).toFixed(1)},${sy(res.p90_curve[d]).toFixed(1)} `;
    for (let d = res.horizon_days; d >= 0; d--) polyPts += `${sx(d).toFixed(1)},${sy(res.p10_curve[d]).toFixed(1)} `;
    svg.appendChild(svgEl("polygon", { points: polyPts.trim(), fill: "#0f6b56", opacity: "0.14" }));

    const linePath = (arr) => arr.map((v, d) => (d === 0 ? "M" : "L") + sx(d).toFixed(1) + "," + sy(v).toFixed(1)).join(" ");
    if (res.delay_days > 0 || state.expenseShockPct > 0) {
      svg.appendChild(svgEl("path", { d: linePath(baseline.p50_curve), fill: "none", stroke: "#7a8c86", "stroke-width": 1.6, "stroke-dasharray": "5 4" }));
    }
    svg.appendChild(svgEl("path", { d: linePath(res.p50_curve), fill: "none", stroke: "#0f6b56", "stroke-width": 2.4 }));
    svg.appendChild(svgEl("path", { d: linePath(res.p10_curve), fill: "none", stroke: "#b42318", "stroke-width": 2 }));

    if (res.zero_day_p10 !== null) {
      const cx = sx(res.zero_day_p10), cy = sy(res.p10_curve[res.zero_day_p10]);
      svg.appendChild(svgEl("circle", { cx, cy, r: 4.5, fill: "#b42318", stroke: "#fff", "stroke-width": 1.5 }));
    } else if (res.crunch_day_p10 !== null) {
      const cx = sx(res.crunch_day_p10), cy = sy(res.p10_curve[res.crunch_day_p10]);
      svg.appendChild(svgEl("circle", { cx, cy, r: 4.5, fill: "#b54708", stroke: "#fff", "stroke-width": 1.5 }));
    }

    box.appendChild(svg);

    const legend = document.getElementById("cf-legend");
    legend.replaceChildren(
      el("span", { className: "legend-item" }, el("span", { className: "legend-swatch", style: "background:#0f6b56;" }), state.lang === "zh" ? "中位 P50 余额" : "P50 Median"),
      el("span", { className: "legend-item" }, el("span", { className: "legend-swatch", style: "background:#b42318;" }), state.lang === "zh" ? "保守 P10 压力线" : "P10 Stress"),
      el("span", { className: "legend-item" }, el("span", { className: "legend-swatch", style: "background:rgba(15,107,86,0.28);height:10px;" }), state.lang === "zh" ? "P10–P90 置信带" : "P10–P90 Band"),
      el("span", { className: "legend-item" }, el("span", { className: "legend-swatch", style: "background:#7a8c86;" }), state.lang === "zh" ? "无冲击基准 P50" : "Baseline P50")
    );
  }

  function renderCashflow() {
    state.ledger.opening_cash = Number(document.getElementById("cf-opening").value) || 0;
    state.ledger.safety_reserve = Number(document.getElementById("cf-reserve").value) || 0;
    state.delayDays = Number(document.getElementById("cf-delay").value) || 0;
    state.delayTarget = document.getElementById("cf-target").value;
    state.expenseShockPct = Number(document.getElementById("cf-shock").value) || 0;

    document.getElementById("cf-delay-label").textContent = state.lang === "zh"
      ? `回款延期天数：+${state.delayDays} 天`
      : `Collection Delay: +${state.delayDays} days`;
    document.getElementById("cf-shock-label").textContent = state.lang === "zh"
      ? `月度固定成本冲击：+${state.expenseShockPct}%`
      : `Monthly Fixed Cost Shock: +${state.expenseShockPct}%`;

    const baseline = ENGINE.simulateCashflowRunway(state.ledger, { horizon_days: 90, simulations: 400, delay_days: 0, expense_shock_pct: 0 });
    const res = ENGINE.simulateCashflowRunway(state.ledger, {
      horizon_days: 90,
      simulations: 400,
      delay_days: state.delayDays,
      delay_target: state.delayTarget,
      expense_shock_pct: state.expenseShockPct / 100
    });
    state.lastRunway = res;
    state.lastBaselineRunway = baseline;

    document.getElementById("kpi-cash").textContent = fmtRmb(res.min_p10_balance);
    document.getElementById("kpi-cash").style.color = res.min_p10_balance < 0 ? "var(--danger)" : (res.min_p10_balance < res.safety_reserve ? "var(--warn)" : "var(--ok)");
    document.getElementById("kpi-cash-meta").textContent = res.zero_day_p10 !== null
      ? (state.lang === "zh" ? `D${res.zero_day_p10} (${res.zero_date_p10}) 跌破 ¥0` : `Breaks ¥0 on D${res.zero_day_p10}`)
      : (res.crunch_day_p10 !== null
        ? (state.lang === "zh" ? `D${res.crunch_day_p10} 低于安全线 · 末期 P50 ${fmtRmb(res.end_p50_balance)}` : `Below reserve D${res.crunch_day_p10} · End ${fmtRmb(res.end_p50_balance)}`)
        : (state.lang === "zh" ? `90 天未触线 · 末期 P50 ${fmtRmb(res.end_p50_balance)}` : `Safe 90d · End ${fmtRmb(res.end_p50_balance)}`));

    document.getElementById("cf-chart-sub").textContent = state.lang === "zh"
      ? `日均刚性支出 ${fmtRmb(res.daily_burn)}（月度 ${fmtRmb(res.monthly_fixed_cost)}）· 低于安全线概率 ${(res.prob_below_reserve * 100).toFixed(1)}%`
      : `Daily burn ${fmtRmb(res.daily_burn)} (${fmtRmb(res.monthly_fixed_cost)}/mo) · Reserve breach prob ${(res.prob_below_reserve * 100).toFixed(1)}%`;

    const actBox = document.getElementById("cf-actions-box");
    actBox.replaceChildren();
    const msgs = state.lang === "en" ? res.actions_en : res.actions_zh;
    for (const m of msgs) {
      const cls = res.zero_day_p10 !== null ? "callout callout-danger" : (res.crunch_day_p10 !== null ? "callout callout-warn" : "callout callout-ok");
      actBox.appendChild(el("div", { className: cls, text: m }));
    }

    renderRunwayChart(res, baseline);

    // Aging cards
    const agingDefs = state.lang === "zh"
      ? [["current", "未到期应收", ""], ["d0_30", "逾期 1-30 天", ""], ["d31_60", "逾期 31-60 天", "overdue-mid"], ["d60_plus", "逾期 60+ 天", "overdue-high"]]
      : [["current", "Current", ""], ["d0_30", "1-30d Overdue", ""], ["d31_60", "31-60d Overdue", "overdue-mid"], ["d60_plus", "60+ Days", "overdue-high"]];
    const agGrid = document.getElementById("aging-grid");
    agGrid.replaceChildren();
    for (const [k, lbl, cls] of agingDefs) {
      const b = res.aging.buckets[k];
      agGrid.appendChild(el("div", { className: "aging-box " + cls },
        el("div", { className: "kpi-label", text: lbl }),
        el("div", { className: "aging-amt tabular", text: fmtRmb(b.amount) }),
        el("div", { className: "kpi-meta", text: state.lang === "zh" ? `${b.count} 笔账单` : `${b.count} invoices` })
      ));
    }

    // AR Table
    const arCols = state.lang === "zh"
      ? ["编号", "客户 / 节点", "金额", "到期日", "账龄状态", "风险", "操作"]
      : ["ID", "Client / Milestone", "Amount", "Due Date", "Status", "Risk", "Action"];
    document.getElementById("ar-thead").replaceChildren(el("tr", {}, ...arCols.map((c, i) => el("th", { className: i === 2 ? "num" : "", text: c }))));
    const arBody = document.getElementById("ar-tbody");
    arBody.replaceChildren();
    for (const rec of state.ledger.receivables) {
      const isPaid = rec.status === "paid";
      const enriched = res.aging.items.find((x) => x.id === rec.id);
      const statusText = isPaid
        ? tr("paidTag")
        : (enriched && enriched.days_overdue > 0
          ? (state.lang === "zh" ? `逾期 ${enriched.days_overdue} 天` : `${enriched.days_overdue}d late`)
          : (state.lang === "zh" ? "未到期" : "Current"));
      const delayedMark = !isPaid && res.delayed_ids.includes(rec.id);
      arBody.appendChild(el("tr", {},
        el("th", { scope: "row", className: "mono", text: rec.id }),
        el("td", { "data-label": arCols[1] },
          el("strong", { text: pick(rec, "client") }),
          el("span", { className: "kpi-meta", style: "display:block;", text: pick(rec, "project") + (delayedMark ? (state.lang === "zh" ? " [模拟延期]" : " [Delayed]") : "") })
        ),
        el("td", { className: "num", "data-label": arCols[2], text: fmtRmb(rec.amount) }),
        el("td", { className: "mono", "data-label": arCols[3], text: rec.due_date }),
        el("td", { "data-label": arCols[4] }, el("span", { className: "badge " + (isPaid ? "badge-ok" : (enriched && enriched.days_overdue > 30 ? "badge-critical" : (enriched && enriched.days_overdue > 0 ? "badge-high" : "badge-low"))), text: statusText })),
        el("td", { "data-label": arCols[5] }, el("span", { className: "badge " + (rec.risk === "high" ? "badge-critical" : (rec.risk === "medium" ? "badge-high" : "badge-accent")), text: rec.risk })),
        el("td", { "data-label": arCols[6] },
          isPaid
            ? el("span", { className: "kpi-meta", text: "--" })
            : el("button", {
              type: "button",
              className: "btn btn-sm",
              text: tr("markPaid"),
              onClick: () => {
                rec.status = "paid";
                state.ledger.opening_cash = (Number(document.getElementById("cf-opening").value) || 0) + Number(rec.amount);
                document.getElementById("cf-opening").value = state.ledger.opening_cash;
                renderCashflow();
              }
            })
        )
      ));
    }
  }

  function renderBench() {
    const b = DATA.benchmark_snapshot;
    document.getElementById("kpi-bench").textContent = b.redline_recall_pct.toFixed(1) + "%";
    document.getElementById("kpi-bench-meta").textContent = state.lang === "zh"
      ? `${b.total_tp}/${b.total_planted_redlines} 命中 · 均耗 ${b.avg_auto_ms} ms`
      : `${b.total_tp}/${b.total_planted_redlines} hits · ${b.avg_auto_ms} ms avg`;
    document.getElementById("bench-note").textContent = state.lang === "en" ? b.benchmark_note_en : b.benchmark_note_zh;

    const kpis = document.getElementById("bench-kpis");
    const cards = state.lang === "zh"
      ? [
          ["红线检出率 (Recall)", b.redline_recall_pct.toFixed(1) + "%", `${b.total_tp}/${b.total_planted_redlines} 项植入红线`],
          ["精确率 (Precision)", b.redline_precision_pct.toFixed(1) + "%", `误报 ${b.total_fp} 项`],
          ["单案平均自动耗时", b.avg_auto_ms.toFixed(1) + " ms", `人工参考基线 ${b.avg_manual_min_est} 分钟`],
          ["单人辅助吞吐提升", b.throughput_multiplier_est + "x", `含 12 分钟人工复核预估`]
        ]
      : [
          ["Redline Recall", b.redline_recall_pct.toFixed(1) + "%", `${b.total_tp}/${b.total_planted_redlines} planted traps`],
          ["Redline Precision", b.redline_precision_pct.toFixed(1) + "%", `${b.total_fp} false positives`],
          ["Avg Pipeline Latency", b.avg_auto_ms.toFixed(1) + " ms", `vs ${b.avg_manual_min_est} min manual ref`],
          ["Est. Solo Throughput", b.throughput_multiplier_est + "x", `incl. 12 min human review`]
        ];
    kpis.replaceChildren(...cards.map(([lbl, val, meta]) =>
      el("div", { className: "kpi-card" },
        el("div", { className: "kpi-label", text: lbl }),
        el("div", { className: "kpi-value tabular", text: val }),
        el("div", { className: "kpi-meta", text: meta })
      )
    ));

    // Architecture SVG
    const archBox = document.getElementById("arch-diagram");
    archBox.replaceChildren();
    const arch = svgEl("svg", { viewBox: "0 0 600 225", role: "img", "aria-label": tr("archTitle") });
    const drawNode = (x, y, w, h, fill, stroke, t1, t2) => {
      arch.appendChild(svgEl("rect", { x, y, width: w, height: h, rx: 10, fill, stroke, "stroke-width": 1.5 }));
      const l1 = svgEl("text", { x: x + w / 2, y: y + 26, "text-anchor": "middle", fill: "#13201d", "font-size": 12.5, "font-weight": 700 });
      l1.textContent = t1;
      const l2 = svgEl("text", { x: x + w / 2, y: y + 45, "text-anchor": "middle", fill: "#4b5c56", "font-size": 10.5 });
      l2.textContent = t2;
      arch.appendChild(l1);
      arch.appendChild(l2);
    };
    const drawArrow = (x1, y1, x2, y2) => {
      arch.appendChild(svgEl("line", { x1, y1, x2, y2, stroke: "#0f6b56", "stroke-width": 2 }));
      arch.appendChild(svgEl("polygon", { points: `${x2},${y2} ${x2 - 7},${y2 - 4} ${x2 - 7},${y2 + 4}`, fill: "#0f6b56" }));
    };

    drawNode(16, 18, 160, 62, "#f2f8f5", "#0f6b56", state.lang === "zh" ? "商务报价 Agent" : "Commercial Agent", state.lang === "zh" ? "RFP -> PERT + 税筹" : "RFP -> PERT + Tax");
    drawNode(220, 18, 160, 62, "#fef6ea", "#b54708", state.lang === "zh" ? "法务审校 Agent" : "Legal Agent", state.lang === "zh" ? "14 红线 + 30/40/30" : "14 Rules + Milestones");
    drawNode(424, 18, 160, 62, "#eef5ff", "#175cd3", state.lang === "zh" ? "财务交付 Agent" : "Finance Agent", state.lang === "zh" ? "90d 蒙特卡洛压测" : "90d Monte Carlo");
    drawArrow(176, 49, 218, 49);
    drawArrow(380, 49, 422, 49);

    drawNode(16, 128, 265, 72, "#ffffff", "#bcc8bf", state.lang === "zh" ? "离线确定性规则引擎 (Zero-Dep)" : "Offline Deterministic Engine", state.lang === "zh" ? "Python stdlib + 同源 JS 镜像" : "Python stdlib + Parity JS");
    drawNode(319, 128, 265, 72, "#ffffff", "#bcc8bf", state.lang === "zh" ? "可选 LLM 适配器 + SQLite 审计" : "Optional LLM + SQLite Audit", state.lang === "zh" ? "Qwen / DeepSeek / OpenAI 兼容" : "Qwen / DeepSeek / OpenAI API");
    arch.appendChild(svgEl("line", { x1: 148, y1: 80, x2: 148, y2: 126, stroke: "#6a7b75", "stroke-width": 1.3, "stroke-dasharray": "4 3" }));
    arch.appendChild(svgEl("line", { x1: 451, y1: 80, x2: 451, y2: 126, stroke: "#6a7b75", "stroke-width": 1.3, "stroke-dasharray": "4 3" }));
    archBox.appendChild(arch);

    // Benchmark latency bar chart
    const cBox = document.getElementById("bench-chart");
    cBox.replaceChildren();
    const W = 600, H = 225, padL = 42, padR = 14, padT = 18, padB = 34;
    const maxMs = Math.max(80, Math.ceil(Math.max.apply(null, b.cases.map((c) => c.auto_ms)) / 20) * 20);
    const barGap = 8;
    const barW = (W - padL - padR - barGap * (b.cases.length - 1)) / b.cases.length;
    const chart = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": tr("benchChartTitle") });
    for (let i = 0; i <= 4; i++) {
      const v = (maxMs / 4) * i;
      const y = padT + (1 - v / maxMs) * (H - padT - padB);
      chart.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#e4e9e4" }));
      const lbl = svgEl("text", { x: padL - 6, y: y + 4, "text-anchor": "end", fill: "#62736d", "font-size": 10 });
      lbl.textContent = Math.round(v) + "ms";
      chart.appendChild(lbl);
    }
    b.cases.forEach((c, idx) => {
      const x = padL + idx * (barW + barGap);
      const bh = (c.auto_ms / maxMs) * (H - padT - padB);
      const y = H - padB - bh;
      const fill = c.verdict === "REDLINE_REQUIRED" ? "#b42318" : (c.verdict === "NEGOTIATE" ? "#b54708" : "#0f6b56");
      chart.appendChild(svgEl("rect", { x, y, width: barW, height: bh, rx: 4, fill }));
      const tx = svgEl("text", { x: x + barW / 2, y: H - 14, "text-anchor": "middle", fill: "#4b5c56", "font-size": 9.5 });
      tx.textContent = c.id.replace("BC", "#");
      chart.appendChild(tx);
    });
    cBox.appendChild(chart);

    // Table
    const cols = state.lang === "zh"
      ? ["编号", "场景", "标准报价", "红线 TP/植入", "隐患", "人工基线(分)", "自动(ms)", "审批结论"]
      : ["ID", "Scenario", "Std Quote", "TP/Planted", "Traps", "Manual(m)", "Auto(ms)", "Verdict"];
    document.getElementById("bench-thead").replaceChildren(el("tr", {}, ...cols.map((c, i) => el("th", { className: i >= 2 && i <= 6 ? "num" : "", text: c }))));
    const tbody = document.getElementById("bench-tbody");
    tbody.replaceChildren();
    for (const c of b.cases) {
      const vBadge = c.verdict === "GO" ? "badge-ok" : (c.verdict === "NEGOTIATE" ? "badge-high" : "badge-critical");
      tbody.appendChild(el("tr", {},
        el("th", { scope: "row", className: "mono", text: c.id }),
        el("td", { "data-label": cols[1], text: pick(c, "name") }),
        el("td", { className: "num", "data-label": cols[2], text: fmtRmb(c.std_quote_rmb) }),
        el("td", { className: "num", "data-label": cols[3], text: `${c.tp}/${c.planted_redlines.length}` }),
        el("td", { className: "num", "data-label": cols[4], text: String(c.traps_caught) }),
        el("td", { className: "num", "data-label": cols[5], text: String(c.manual_min_est) }),
        el("td", { className: "num", "data-label": cols[6], text: c.auto_ms.toFixed(1) }),
        el("td", { "data-label": cols[7] }, el("span", { className: "badge " + vBadge, text: c.verdict }))
      ));
    }
  }

  function runPipelineUI() {
    const sc = DATA.presets.scenarios.find((s) => s.id === state.scenarioId) || DATA.presets.scenarios[0];
    const rfp = document.getElementById("rfp-input").value;
    const contract = document.getElementById("contract-input").value;
    const rate = Number(document.getElementById("day-rate-input").value) || 1500;
    const cost = Number(document.getElementById("direct-cost-input").value) || 0;
    const res = ENGINE.runThreeAgentPipeline(pick(sc, "name"), rfp, contract, DATA.redlines, state.ledger, { day_rate: rate, direct_cost: cost });

    const panel = document.getElementById("pipeline-panel");
    panel.hidden = false;
    document.getElementById("pipeline-title").textContent = state.lang === "zh"
      ? `三 Agent 联合审批完成（${res.elapsed_ms.toFixed(1)} ms）`
      : `3-Agent Review Complete (${res.elapsed_ms.toFixed(1)} ms)`;
    document.getElementById("pipeline-verdict").textContent = pick(res, "verdict");
    const badge = document.getElementById("pipeline-badge");
    badge.textContent = res.verdict;
    badge.className = "badge " + (res.verdict === "GO" ? "badge-ok" : (res.verdict === "REDLINE_REQUIRED" ? "badge-critical" : "badge-high"));

    const steps = document.getElementById("pipeline-steps");
    steps.replaceChildren(...res.agents.map((a) =>
      el("div", { className: "agent-step" },
        el("div", { className: "agent-step-head" },
          el("span", { text: pick(a, "role") }),
          el("span", { className: "mono kpi-meta", text: a.elapsed_ms.toFixed(1) + " ms" })
        ),
        el("p", { text: pick(a, "output") })
      )
    ));
  }

  function updateAll() {
    renderQuoting();
    renderAudit();
    renderCashflow();
    renderBench();
  }

  // Accessible tabs wiring (roving tabindex + Arrow/Home/End + hidden=until-found + beforematch)
  function initTabs() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = tabs.map((t) => document.querySelector('[role="tabpanel"][aria-labelledby="' + t.id + '"]'));

    function activate(tab, focusTab) {
      tabs.forEach((t, idx) => {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        t.tabIndex = selected ? 0 : -1;
        const p = panels[idx];
        if (selected) {
          p.removeAttribute("hidden");
          p.tabIndex = 0;
        } else {
          p.hidden = "until-found";
          p.removeAttribute("tabindex");
        }
      });
      if (focusTab) tab.focus();
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }

    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activate(tab, false));
      tab.addEventListener("keydown", (e) => {
        let next = -1;
        if (e.key === "ArrowRight") next = (idx + 1) % tabs.length;
        else if (e.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = tabs.length - 1;
        if (next >= 0) {
          e.preventDefault();
          activate(tabs[next], true);
        }
      });
      panels[idx].addEventListener("beforematch", () => activate(tab, false));
    });
  }

  function init() {
    applyStaticI18n();
    initTabs();

    document.getElementById("btn-lang-toggle").addEventListener("click", () => {
      state.lang = state.lang === "zh" ? "en" : "zh";
      applyStaticI18n();
      renderScenarioChips();
      updateAll();
      if (!document.getElementById("pipeline-panel").hidden) runPipelineUI();
    });

    document.getElementById("btn-run-pipeline").addEventListener("click", runPipelineUI);
    document.getElementById("btn-close-pipeline").addEventListener("click", () => {
      document.getElementById("pipeline-panel").hidden = true;
    });

    ["rfp-input", "day-rate-input", "direct-cost-input"].forEach((id) => {
      document.getElementById(id).addEventListener("input", () => {
        renderQuoting();
        renderAudit();
      });
    });
    document.getElementById("contract-input").addEventListener("input", renderAudit);

    ["cf-opening", "cf-reserve", "cf-delay", "cf-target", "cf-shock"].forEach((id) => {
      document.getElementById(id).addEventListener("input", renderCashflow);
    });

    document.querySelectorAll("#cf-preset-chips .btn-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#cf-preset-chips .btn-chip").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById("cf-delay").value = btn.getAttribute("data-delay");
        document.getElementById("cf-target").value = btn.getAttribute("data-target");
        document.getElementById("cf-shock").value = btn.getAttribute("data-shock");
        renderCashflow();
      });
    });

    document.getElementById("btn-reset-ledger").addEventListener("click", () => {
      state.ledger = JSON.parse(JSON.stringify(DATA.presets.default_ledger));
      document.getElementById("cf-opening").value = state.ledger.opening_cash;
      document.getElementById("cf-reserve").value = state.ledger.safety_reserve;
      renderCashflow();
    });

    document.getElementById("btn-export-md").addEventListener("click", () => {
      if (!state.lastQuote) return;
      downloadFile("soloforge-quote-" + state.scenarioId + ".md", ENGINE.quoteToMarkdown(state.lastQuote), "text/markdown;charset=utf-8");
      showToast(tr("exportedMd"));
    });
    document.getElementById("btn-export-csv").addEventListener("click", () => {
      if (!state.lastQuote) return;
      downloadFile("soloforge-pert-" + state.scenarioId + ".csv", ENGINE.quoteToCsv(state.lastQuote), "text/csv;charset=utf-8");
      showToast(tr("exportedCsv"));
    });

    selectScenario(state.scenarioId, true);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
