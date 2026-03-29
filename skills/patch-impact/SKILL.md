# Patch Impact Sub-Skill
# Single Component Impact Analysis

---

## Goal
Analyze the full blast radius of patching a single middleware component —
upstream dependencies, downstream consumers, service disruption windows,
and recommended testing checkpoints.

---

## Inputs
- `<component>`: Component name (e.g., apache-2.4.51, tomcat-9.0.68)
- `workspace/current_state.json`: Current environment state
- `workspace/dependencies.json`: Dependency map (generate if not present)

---

## Execution Steps

### Step 1 — Identify Component
Search `workspace/current_state.json` for the component by name or type.
If not found, say: `⚠ Component '{component}' not found in current scan. Run /patch audit first.`

### Step 2 — Build Impact Tree
Using `workspace/dependencies.json`, trace:
- **Upstream**: What does this component depend on?
- **Downstream**: What applications/services depend on this component?
- **Peer**: What components share the same server/cluster?

### Step 3 — Estimate Disruption Window
Based on component type:
| Component | Estimated Downtime | Hot-Swap Possible |
|-----------|-------------------|-------------------|
| Apache    | 2–5 min           | Yes (graceful restart) |
| Tomcat    | 5–15 min          | Partial (session drain) |
| WebSphere | 20–45 min         | No (full restart) |
| WebLogic  | 15–30 min         | Partial (managed server) |
| Documentum | 30–60 min        | No |
| Ab Initio | Variable          | No |

### Step 4 — Generate Testing Checklist
For each downstream application identified:
- [ ] Health check endpoint: {endpoint}
- [ ] Smoke test: {critical_transaction}
- [ ] Performance baseline: {metric}

### Step 5 — Recommend Patch Window
Based on downstream app criticality:
- CRITICAL downstream → recommend off-peak weekend window
- HIGH downstream → recommend weekday 11pm–3am window
- LOW downstream → can patch during business hours

---

## Output Format

```markdown
## Impact Analysis: {component} ({env})

### Blast Radius
- Upstream Dependencies: {list}
- Downstream Consumers : {count} applications — {list}
- Peer Components       : {list}

### Disruption Estimate
- Estimated Downtime: {N} minutes
- Hot-Swap Possible : {Yes/No}
- Session Impact    : {description}

### Recommended Window
- {window recommendation with rationale}

### Testing Checklist
{checklist}

### Risk if NOT Patched
- {CVE details and exploitation risk}
```
