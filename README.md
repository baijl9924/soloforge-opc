# 独行工坊 SoloForge

面向中国一人公司（OPC）、独立开发者和自由职业者的本地优先 AI 商业运营工作台。无需额外配置法务、财务和项目经理，一个人也能把商机拆解、含税报价、合同红线审查和 90 天回款跑道管理串成一条可审计流程。

在线演示：[https://baijl9924.github.io/soloforge-opc/](https://baijl9924.github.io/soloforge-opc/)  
参赛方案书：[OPC_PROPOSAL_CN.md](OPC_PROPOSAL_CN.md)

## 解决什么问题

单人承接 5-20 个定制软件或 AI 应用项目时，真正消耗精力和吞噬利润的往往不是写代码，而是三件事：需求模糊导致固定总价失控、合同里藏着无限责任或账期陷阱、大客户延期回款导致个人现金流突然断裂。

SoloForge 把这三个高频动作做成可离线运行、结果可复核的工具：

- 商机拆解与 PERT 报价（`quoting.py`）：解析中英文客户需求（RFP 或微信沟通记录），拆分交付模块，识别历史数据清洗、后续加模块、永久免费运维等范围隐患，基于 PERT 三点估算给出基础版、标准版（P85）、旗舰版（P95）报价，并同屏对比个体户/小规模 1% 普票、3% 征收率与一般纳税人 6% 专票的净到手差异。
- 合同红线体检（`contract_audit.py`）：对照 14 条常见外包合同风险规则扫描中英文条款，标出命中片段、风险权重和可复制的替换措辞，并自动生成 30/40/30 安全分期付款节点（全额结清尾款后再移交源码与知识产权）。
- 90 天现金流跑道压测（`cashflow.py`）：基于 SQLite 管理应收账款、账龄分层（未到期、1-30 天、31-60 天、60+ 天）和月度固定成本，采用固定种子 Mulberry32 蒙特卡洛仿真（400 条路径），一键模拟大客户延期 30/45/60 天或成本上浮冲击，提示可能跌破安全红线或 0 元的具体日期。
- 三 Agent 协同审批与 12 组回归基准（`workflow_bench.py`）：顺序编排商务报价 Agent、法务审校 Agent、财务交付 Agent，将每次审批记录写入 SQLite `agent_runs` 表，并附带可复现的 12 组基准用例。

## 快速开始

Python 后端仅使用标准库（Python 3.10-3.12，`sqlite3`、`http.server`、`urllib.request`），不依赖二进制包。

```bash
pip install -e ".[dev]"

# 启动本地 REST API 与前端工作台
python -m soloforge serve --port 8787

# 运行 12 组 OPC 效能基准测试
python -m soloforge bench

# 运行单个场景的三 Agent 联合审批
python -m soloforge pipeline --scenario rag-enterprise

# 运行报价、合同审校或现金流压力测试
python -m soloforge quote --text "搭建企业 RAG 知识库，支持 PDF 解析和 Docker 部署" --rate 1600 --format markdown
python -m soloforge audit --text "合同签署之日知识产权归甲方，账期 90 个自然日。" --amount 45000
python -m soloforge cashflow --delay 30 --target largest

# 运行完整测试套件（含 Python 与前端 JS 引擎一致性和随机序列逐位对齐校验）
pytest -v
```

可选 LLM 增强模式：设置环境变量 `SOLOFORGE_API_BASE`、`SOLOFORGE_API_KEY` 和 `SOLOFORGE_MODEL`（兼容 Qwen / DeepSeek / OpenAI Chat Completions 接口）即可在确定性结果之上叠加自然语言谈判建议。未配置或网络不可用时自动退回离线确定性模式。

## 基准与验证结果

在仓库内置的 12 组一人公司回归用例（涵盖 RAG 知识库、跨境独立站、微信小程序、边缘视觉固件、多租户中台、OCR 自动化、科研可视化、设备巡检、出海客服插件等场景，共植入 44 项红线）上，当前本地实测结果如下：

- 红线检出率（Recall）：100.0%（44/44）
- 红线精确率（Precision）：100.0%（0 误报）
- 累计识别范围蔓延隐患：10 项
- 单案平均自动耗时：约 34-44 ms（不同硬件略有波动；对比单人人工估算基线 122.5 分钟）
- 自动化测试：31/31 通过（含全部 14 条红线单测、REST API 与路径穿越防护测试，以及 `docs/engine.js` 与 Python 引擎的蒙特卡洛曲线逐点一致测试）

说明：12 组用例属于仓库内可复现回归测试集，用于检验规则完整性与工程稳定性；人工耗时 122.5 分钟与复核耗时 12 分钟为单人承接外包场景的经验参考估计，非外部抽样调研数据。财税测算表为通用估算口径，具体开票和核定征收规则以主管税务机关为准。

## 目录结构

- `src/soloforge/`：Python 后端引擎、REST API 服务和 CLI 入口（含 `data/presets.json` 和 `data/redlines.json` 唯一数据源）。
- `docs/`：零外部 CDN 依赖的静态前端工作台（GitHub Pages 直接托管），支持中英文实时切换、Markdown/CSV 导出和浏览器端离线运行。
- `scripts/sync_web_data.py`：把 `presets.json`、`redlines.json` 和实时基准快照同步到 `docs/data.js`。
- `tests/`：pytest 单元测试、API 集成测试与 Node.js 前后端一致性测试。
- `OPC_PROPOSAL_CN.md`：面向 2027 上海 OPC 超级个体创新创业大赛与商汤小浣熊长三角 OPC 大赛的双赛方案书。

## 许可证

MIT License
