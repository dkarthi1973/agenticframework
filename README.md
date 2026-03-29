# MAMP v2 — Middleware Patch Intelligence
## SDK-Native Multi-Agent Middleware Automation Platform

> Enterprise banking-grade middleware patching with AI-powered risk assessment.
> Two execution modes: Claude Code Skills (interactive) + Anthropic SDK (programmatic).

---

## Quick Start

### No API key — offline demo
```bat
pip install reportlab pydantic
python demo_run.py --env PROD
```

### With API key — SDK-native agents
```bat
pip install anthropic pydantic reportlab
set ANTHROPIC_API_KEY=sk-ant-your-key-here

python sdk_run.py --env DEV                    # orchestrator agent loop
python sdk_run.py --env PROD --mode parallel   # Batch API 5-agent fan-out
python sdk_run.py --env PROD --stream          # stream tokens to console
python sdk_run.py --env PROD --thinking        # extended thinking mode
```

### Claude Code Skills (interactive terminal)
```bat
install.bat
claude
/patch audit PROD
/patch impact websphere-prod-01
/patch report PROD
```

---

## Architecture

```
mamp-v2/
│
│── EXECUTION MODES ──────────────────────────────────────────────────
│
├── sdk_run.py               SDK-native entry point (agent/parallel/async/demo)
├── demo_run.py              Offline pipeline (no API key needed)
│
│── SDK-NATIVE AGENT LAYER (NEW in v2) ───────────────────────────────
│
├── sdk_agents/
│   ├── agent_loop.py        PRAL loop — Plan→Reason→Act→Learn, ~120 lines, no framework
│   ├── tools.py             10 tool definitions (JSON schema) + dispatch handlers
│   ├── parallel_agents.py   Pattern A: Batch API (50% cheaper) | Pattern B: asyncio
│   └── hitl.py              HITL approval gate — swappable backend
│
│── PYDANTIC MODELS (NEW in v2) ───────────────────────────────────────
│
├── models/
│   └── mamp_models.py       ComponentState, CVEEntry, AgentScores, AuditEntry etc.
│
│── CLAUDE CODE SKILLS LAYER (unchanged from v1) ─────────────────────
│
├── patch/SKILL.md           Orchestrator — routes /patch commands
├── skills/
│   ├── patch-audit/         5-agent parallel risk audit
│   ├── patch-impact/        Blast radius analysis
│   ├── patch-schedule/      Banking-calendar patch window
│   ├── patch-rollback/      LIFO rollback plan
│   └── patch-report/        Executive PDF report
├── agents/
│   ├── patch-dependency.md  30% — dependency chain
│   ├── patch-risk.md        25% — CVE + CVSS
│   ├── patch-compliance.md  20% — RBI / PCI-DSS
│   ├── patch-performance.md 15% — downtime estimation
│   └── patch-approval.md   10% — CAB / RFC / HITL
│
│── PYTHON UTILITIES (unchanged from v1) ─────────────────────────────
│
├── scripts/
│   ├── scan_middleware.py   demo / Ansible / ServiceNow scanner
│   ├── check_dependencies.py topological sort, SPOF detection
│   └── generate_report.py  Markdown + ReportLab PDF
│
└── workspace/               Shared file-system memory (JSON + Markdown + PDF)
```

---

## SDK vs Framework — Key Differences

| Concern | Framework (v1 LangGraph) | SDK-native (v2) |
|---------|--------------------------|-----------------|
| Agent definition | StateGraph + nodes | messages list + stop_reason |
| Tool registration | @tool decorator | JSON schema dict |
| Parallel agents | parallel branches + join | Batch API or asyncio.gather() |
| HITL gate | interrupt_before() | tool_use block detection |
| Cost control | no caching | cache_control: ephemeral |
| Dependencies | langgraph, langchain, anthropic... | anthropic only |
| Lines of code | ~400 framework + ~200 app | ~150 total |

---

## Scoring Methodology

| Agent | Weight | Signals |
|-------|--------|---------|
| dependency | 30% | SPOFs, circular deps, downstream count |
| risk | 25% | CVSS score, exploit, EOL, version gap |
| compliance | 20% | RBI SLA breach days, PCI-DSS scope |
| performance | 15% | downtime estimate, JVM changes |
| approval | 10% | RFC raised, rollback plan, CAB |

Risk levels: LOW (0–30) · MEDIUM (31–60) · HIGH (61–85) · CRITICAL (86–100)

---

## HITL Approval Gates

| Env | Approver | SDK implementation |
|-----|----------|--------------------|
| DEV | None | Auto-proceeds |
| SIT (CRITICAL) | Team Lead | hitl_gate(approval_tier=L1) |
| UAT | Change Manager | hitl_gate(approval_tier=CHANGE_MANAGER) |
| PROD | L1 Technical + L2 Senior Mgr | hitl_gate(L1) then hitl_gate(L2) |

Replace `_get_operator_input()` in `sdk_agents/hitl.py` with your enterprise mechanism:
Teams adaptive card, ServiceNow workflow, REST endpoint.

---

## Enhancement Use Cases (v2)

| UC | What | Files |
|----|------|-------|
| UC-1 | ServiceNow CMDB live source | scripts/sources/servicenow_source.py |
| UC-2 | AppDynamics APM baseline | scripts/appdynamics_baseline.py |
| UC-3 | Ansible playbook generator | scripts/generate_playbook.py |
| UC-4 | FastAPI REST wrapper | api/main.py |
| UC-5 | Streamlit dashboard | ui/dashboard.py |
| UC-6 | LangGraph nightly pipeline | langgraph/nightly_patch_graph.py |
| UC-7 | Teams + email alerting | scripts/notify.py |
| UC-8 | Add new subagent pattern | agents/patch-capacity.md |
| UC-9 | Pydantic models (built in) | models/mamp_models.py |
| UC-10 | ChromaDB RAG history | scripts/index_reports.py |

See `MAMP_v2_Summary.docx` for full code samples for each UC.

---

## Requirements

```
anthropic>=0.40.0     # SDK-native agents
pydantic>=2.5.0       # data contracts
reportlab>=4.0.0      # PDF reports (optional)
```

Full list: `requirements.txt`

---

Author: Karthi | Banking IT & Middleware Automation | MAMP v2
