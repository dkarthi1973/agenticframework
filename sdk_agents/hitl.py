"""
sdk_agents/hitl.py
MAMP v2 — Human-in-the-Loop (HITL) approval gate.

Pattern: detect tool_use block → pause → collect operator input → return tool_result.
No framework plumbing. No interrupt_before(). No StreamWriter.
Just a standard Python input() call (replaceable with a REST endpoint or Teams message).

In production, replace _get_operator_input() with your approval mechanism:
  - REST endpoint polled by the agent loop
  - Microsoft Teams adaptive card with Approve/Reject buttons
  - ServiceNow workflow approval task
  - Email with signed approval link
"""

from __future__ import annotations
import os, json, datetime
from pathlib import Path
from models.mamp_models import ApprovalRecord


# ── Display Helpers ────────────────────────────────────────────────────────────

def _build_approval_banner(inp: dict) -> str:
    env   = inp.get("environment", "?")
    score = inp.get("overall_score", "?")
    level = inp.get("overall_level", "?")
    tier  = inp.get("approval_tier", "L1")
    summ  = inp.get("summary", "")

    tier_labels = {
        "L1":              "Technical Lead (L1)",
        "L2":              "Senior Manager (L2)",
        "CHANGE_MANAGER":  "Change Manager",
    }
    approver_label = tier_labels.get(tier, tier)

    lines = [
        "",
        "━" * 56,
        f"  ⚠   APPROVAL REQUIRED — {env}",
        "━" * 56,
        f"  Environment    : {env}",
        f"  Risk Score     : {score}/100  [{level}]",
        f"  Approver       : {approver_label}",
        f"  Summary        : {summ}",
        "━" * 56,
        "  Type APPROVE to proceed  |  ABORT to cancel",
        "━" * 56,
        "",
    ]
    return "\n".join(lines)


def _get_operator_input(prompt: str) -> str:
    """
    Collect approval input from the operator.

    Swap this function for your enterprise approval mechanism:
      - ServiceNow approval: poll change request state
      - Teams bot: post card and poll for response
      - REST endpoint: POST /approvals and GET /approvals/{id}
    """
    # Non-interactive mode (CI / headless): read from env var
    env_decision = os.getenv("MAMP_AUTO_APPROVE", "").upper()
    if env_decision in ("APPROVE", "ABORT"):
        print(f"[HITL] Auto-decision from MAMP_AUTO_APPROVE: {env_decision}")
        return env_decision

    # Interactive mode: prompt operator
    try:
        return input(prompt).strip().upper()
    except (EOFError, KeyboardInterrupt):
        return "ABORT"


def _write_approval_record(record: ApprovalRecord) -> None:
    """Persist approval record for compliance audit."""
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = Path(f"workspace/approval_{record.environment}_{ts}_{record.approver}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write(record.model_dump_json(indent=2))

    # Also append to audit trail
    audit = Path("workspace/audit_trail.log")
    with open(audit, "a") as f:
        f.write(
            f"[{record.timestamp}] ACTION=approval ENV={record.environment} "
            f"USER={record.approver} LEVEL={record.level} DECISION={record.decision}\n---\n"
        )

    print(f"[HITL] Approval record saved: {path}")


# ── Main Gate ─────────────────────────────────────────────────────────────────

def hitl_gate(inp: dict) -> dict:
    """
    Main HITL approval gate called by the tools.dispatch() function.

    Flow:
      1. Display risk summary to operator
      2. Wait for APPROVE / ABORT input
      3. Write approval record to workspace/
      4. Return decision as tool_result JSON

    Returns:
        dict with keys: decision, approver, timestamp, risk_score, notes
    """
    env   = inp.get("environment", "PROD")
    score = inp.get("overall_score", 0)
    level = inp.get("overall_level", "UNKNOWN")
    tier  = inp.get("approval_tier", "L1")

    banner = _build_approval_banner(inp)
    print(banner)

    # For PROD dual-approval, we request L1 then L2
    if env == "PROD" and tier == "L1":
        print("  PROD requires DUAL APPROVAL (L1 Technical Lead + L2 Senior Manager)")
        print("  This is the L1 approval request.\n")

    decision = _get_operator_input("  Your decision: ")

    if decision not in ("APPROVE", "ABORT"):
        print(f"  Invalid response '{decision}'. Treating as ABORT.")
        decision = "ABORT"

    approver = os.getenv("MAMP_APPROVER") or os.getenv("USERNAME") or os.getenv("USER") or "operator"
    timestamp = datetime.datetime.now().isoformat()

    # Persist record
    try:
        record = ApprovalRecord(
            timestamp=timestamp,
            environment=env,
            approver=approver,
            level=tier if tier in ("L1", "L2") else "L1",
            decision=decision,
            reason=inp.get("summary", ""),
            risk_score=score,
            risk_level=level,
        )
        _write_approval_record(record)
    except Exception as e:
        print(f"[HITL] Warning: could not persist approval record: {e}")

    status = "APPROVED" if decision == "APPROVE" else "ABORTED"
    print(f"\n  [{status}] Decision recorded by {approver} at {timestamp}\n")

    return {
        "decision":   decision,
        "approver":   approver,
        "timestamp":  timestamp,
        "risk_score": score,
        "risk_level": level,
        "status":     status,
    }


def requires_hitl(environment: str, overall_score: int) -> list[str]:
    """
    Determine which HITL tiers are required for this environment and score.

    Returns list of approval_tier strings to request in sequence.
    """
    if environment == "PROD":
        return ["L1", "L2"]               # Always dual for PROD
    if environment == "UAT":
        return ["CHANGE_MANAGER"]          # Change Manager for UAT
    if environment == "SIT" and overall_score >= 86:
        return ["L1"]                      # Team Lead for SIT CRITICAL
    return []                              # DEV and low-risk SIT: no approval
