# Patch Audit Sub-Skill
# Full 5-Agent Parallel Patch Risk Audit

---

## Goal
Perform a comprehensive patch risk assessment for a given environment by:
1. Running the middleware scanner to get current state
2. Launching 5 parallel specialist subagents
3. Aggregating weighted scores into an overall risk assessment
4. Generating a complete PATCH-AUDIT report with actionable recommendations

---

## Inputs
- `<env>`: Environment name (DEV | SIT | UAT | PROD)
- `workspace/current_state.json`: Output from scan_middleware.py (auto-generated)

---

## Execution Steps

### Step 1 — Confirm Environment
Ask the operator:
```
Environment: {env}
Proceed with full patch audit? (yes/no)
```
If no → abort and log cancellation to audit_trail.log

### Step 2 — Run Middleware Scanner
Execute:
```bash
python scripts/scan_middleware.py --env {env} --output workspace/current_state.json
```
Display: `✓ Middleware scan completed — {N} components found`

### Step 3 — Run Dependency Mapper
Execute:
```bash
python scripts/check_dependencies.py --input workspace/current_state.json --output workspace/dependencies.json
```
Display: `✓ Dependency map built — {N} relationships mapped`

### Step 4 — Launch 5 Parallel Subagents
Read and execute ALL of the following simultaneously (parallel execution):

| Agent File | Specialist Role | Weight |
|-----------|-----------------|--------|
| `agents/patch-dependency.md` | Dependency chain analyst | 30% |
| `agents/patch-risk.md` | CVE & version risk scorer | 25% |
| `agents/patch-compliance.md` | Banking compliance checker | 20% |
| `agents/patch-performance.md` | Performance impact analyst | 15% |
| `agents/patch-approval.md` | Change advisory coordinator | 10% |

Each agent reads `workspace/current_state.json` and `workspace/dependencies.json`.

### Step 5 — Aggregate Scores
Calculate:
```
Overall Risk Score = (
  dependency_score * 0.30 +
  risk_score       * 0.25 +
  compliance_score * 0.20 +
  performance_score * 0.15 +
  approval_score   * 0.10
)
```
Round to nearest integer. Map to risk level:
- 0–30   → LOW
- 31–60  → MEDIUM
- 61–85  → HIGH
- 86–100 → CRITICAL

### Step 6 — HITL Gate (UAT and PROD only)
If environment is UAT or PROD:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ⚠️  AUDIT REPORT READY — APPROVAL REQUIRED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Environment : {env}
Risk Score  : {score}/100 [{level}]
Components  : {N} assessed
Patch Window: {recommended window from schedule agent}

Type APPROVE to generate full report and proceed
Type ABORT   to cancel and save draft only
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```
Wait for operator response. Log response to audit_trail.log.

### Step 7 — Generate Report
Execute:
```bash
python scripts/generate_report.py \
  --input workspace/current_state.json \
  --scores workspace/agent_scores.json \
  --env {env} \
  --output workspace/PATCH-AUDIT-{env}-{timestamp}.md
```

### Step 8 — Log Completion
Write to `workspace/audit_trail.log`:
```
[{timestamp}] ACTION=patch-audit ENV={env} STATUS=completed
  RISK_SCORE={score}/100 RISK_LEVEL={level}
  REPORT=workspace/PATCH-AUDIT-{env}-{timestamp}.md
---
```

---

## Output Format

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  MIDDLEWARE PATCH AUDIT — {ENV}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✓ Dependency Analysis      — {score}/100
  ✓ CVE & Version Risk       — {score}/100
  ✓ Compliance Assessment    — {score}/100
  ✓ Performance Impact       — {score}/100
  ✓ Change Advisory          — {score}/100
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Overall Patch Risk Score: {score}/100 [{level}]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Full report: workspace/PATCH-AUDIT-{env}-{timestamp}.md
```
