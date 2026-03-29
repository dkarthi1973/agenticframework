# Patch Schedule Sub-Skill
# Optimized Patch Window Planning & Sequencing

---

## Goal
Generate an optimized, sequenced patch execution plan that minimizes service
disruption, respects banking business calendars, satisfies compliance change
windows, and provides parallel execution opportunities where safe.

---

## Inputs
- `workspace/current_state.json`: Component inventory with risk scores
- `workspace/dependencies.json`: Dependency tree (required for sequencing)
- `<env>`: Target environment

---

## Execution Steps

### Step 1 — Load Risk-Sorted Component List
Read all components from `workspace/current_state.json`.
Sort by: CRITICAL first → HIGH → MEDIUM → LOW.

### Step 2 — Build Dependency-Safe Sequence
Rule: A component can only be patched AFTER all its dependencies are patched
and verified. Use the dependency tree from `workspace/dependencies.json`.

Example safe order for typical banking middleware stack:
1. OS/JDK patches (no dependencies)
2. Web Server (Apache) — depends on OS
3. Application Server (Tomcat/WebSphere) — depends on JDK
4. Integration layer (MQ, ESB) — depends on App Server
5. Application tier (deployed apps) — depends on all above

### Step 3 — Identify Parallelization Opportunities
Components on DIFFERENT servers with NO shared dependencies can be patched
in parallel. Mark these clearly.

### Step 4 — Map to Banking Calendar
Apply these exclusion windows automatically:
- Month-end (last 3 business days): NO PROD patches
- Quarter-end: NO PROD patches (week before and after)
- RBI reporting dates: NO changes in 48-hour window
- National holidays: No patches
- Monday 8am–12pm: Peak banking hours — avoid

### Step 5 — Generate Execution Timeline

---

## Output Format

```markdown
## Patch Schedule: {ENV} — Generated {date}

### Execution Summary
| Phase | Components | Est. Duration | Window |
|-------|-----------|---------------|--------|
| Phase 1 — Critical | {list} | {time} | {window} |
| Phase 2 — High Risk | {list} | {time} | {window} |
| Phase 3 — Medium Risk | {list} | {time} | {window} |

### Phase 1 — Critical Components (patch first)
**Start Window**: {recommended datetime}
**Sequence**:
1. {component} — {rationale} — Est: {N} min
2. {component} — {rationale} — Est: {N} min
**Parallel Group A** (can execute simultaneously):
  - {component A1} on {server}
  - {component A2} on {server}

### Validation Gates Between Phases
After each phase, verify:
- [ ] All patched components responding to health checks
- [ ] No error spike in AppDynamics (baseline ±10%)
- [ ] ServiceNow change record updated to IN PROGRESS
- [ ] Rollback timer reset

### Exclusion Dates Applied
{list of excluded dates and reasons}

### Total Estimated Duration
{total calendar days with parallel execution factored in}
```
