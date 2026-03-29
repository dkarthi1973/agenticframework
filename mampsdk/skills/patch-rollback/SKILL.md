# Patch Rollback Sub-Skill
# Rollback Plan Generator

---

## Goal
Generate a complete, executable rollback plan for the most recent patch
operation. The plan must be runnable by an on-call engineer at 2am without
needing to contact the original patch engineer.

---

## Inputs
- `workspace/PATCH-AUDIT-{env}-{latest}.md`: Most recent audit report
- `workspace/current_state.json`: Pre-patch state snapshot
- `<env>`: Environment to roll back

---

## Execution Steps

### Step 1 — Identify Last Patch Operation
Check `workspace/audit_trail.log` for the most recent completed patch entry.
Display it to the operator for confirmation.

### Step 2 — Verify Rollback Feasibility
For each patched component, check:
- Is the previous version package still available? (RPM/tar cache)
- Are config backups available? (check workspace/backups/)
- Is there a DB schema change involved? (flag as COMPLEX ROLLBACK)
- Were any third-party integrations reconfigured? (flag)

### Step 3 — PROD Rollback HITL Gate
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ⚠️  ROLLBACK PLAN REQUEST — APPROVAL REQUIRED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Environment     : {env}
Last Patch Date : {date}
Components      : {list}
Rollback Reason : {ask operator to provide reason}

Provide rollback reason, then type CONFIRM to generate plan
Type ABORT to cancel
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### Step 4 — Generate Rollback Plan

---

## Output Format

```markdown
# ROLLBACK PLAN — {ENV} — {date}
## ⚠ DO NOT EXECUTE WITHOUT APPROVAL

### Pre-Rollback Checklist
- [ ] ServiceNow Emergency Change Request raised: {CR-number}
- [ ] On-call manager notified: {contact}
- [ ] Snapshot/backup verified at: workspace/backups/
- [ ] Health check baseline captured: {timestamp}

### Rollback Sequence (execute in REVERSE patch order)

#### Step 1: Rollback {component-N} (Last In, First Out)
```bash
# Stop service
{stop_command}

# Restore previous version
{restore_command}

# Restore config backup
{config_restore_command}

# Start service
{start_command}

# Verify
{health_check_command}
```
Expected output: {expected_output}
If different: STOP — escalate to {contact}

#### Step 2: Rollback {component-N-1}
{same pattern}

### Validation After Full Rollback
- [ ] All services responding: {health_check_urls}
- [ ] AppDynamics error rate back to baseline
- [ ] Business transaction test: {test_name} passing
- [ ] ServiceNow CR updated to ROLLED BACK

### Rollback Time Estimate
- Total estimated rollback time: {N} minutes
- Point of no return: {description if any}

### Escalation Contacts
| Role | Name | Contact |
|------|------|---------|
| Patch Engineer | {name} | {contact} |
| L2 Middleware | {name} | {contact} |
| Incident Manager | {name} | {contact} |
```
