"""
sdk_agents/tools.py
MAMP v2 — SDK-native tool definitions and handlers.

Two parts:
1. TOOL_DEFINITIONS  — list of JSON schema dicts passed to the Anthropic API
2. Tool handler functions — pure Python, called when Claude returns a tool_use block

Design rule: handlers are deterministic. No LLM calls inside a tool handler.
All reasoning stays in the model; all computation stays here.
"""

from __future__ import annotations
import json, subprocess, sys, os, datetime
from pathlib import Path
from typing import Any


# ── Tool Definitions (JSON Schema) ────────────────────────────────────────────
# These are passed directly to client.messages.create(tools=[...])
# No decorators, no registries — plain dicts.

SCAN_TOOL = {
    "name": "scan_middleware",
    "description": (
        "Scan middleware components in the target environment. "
        "Returns current state JSON with component versions, CVEs, configs. "
        "Must be called before any analysis tools."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {
                "type": "string",
                "enum": ["DEV", "SIT", "UAT", "PROD"],
                "description": "Target environment to scan"
            },
            "mode": {
                "type": "string",
                "enum": ["demo", "ansible", "servicenow"],
                "description": "Data source mode",
                "default": "demo"
            }
        },
        "required": ["environment"]
    }
}

DEPENDENCY_TOOL = {
    "name": "map_dependencies",
    "description": (
        "Build dependency graph from current_state.json. "
        "Returns safe patch ordering, circular dependency detection, "
        "parallel execution groups, and single points of failure."
    ),
    "input_schema": {
        "type": "object",
        "properties": {},
        "required": []
    }
}

SCORE_DEPENDENCY_TOOL = {
    "name": "score_dependency_risk",
    "description": (
        "Analyse dependency chain risk for all components. "
        "Returns dependency risk score 0-100 with findings and safe patch order."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]}
        },
        "required": ["environment"]
    }
}

SCORE_CVE_TOOL = {
    "name": "score_cve_risk",
    "description": (
        "Score CVE and version currency risk for all components. "
        "Returns risk score 0-100 with CVE details, CVSS scores, and EOL flags."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]}
        },
        "required": ["environment"]
    }
}

SCORE_COMPLIANCE_TOOL = {
    "name": "score_compliance",
    "description": (
        "Score banking compliance posture — RBI SLA, PCI-DSS, CAB requirements. "
        "Returns compliance score 0-100 with breach details and recommendations."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]}
        },
        "required": ["environment"]
    }
}

SCORE_PERFORMANCE_TOOL = {
    "name": "score_performance_impact",
    "description": (
        "Estimate downtime, JVM changes, and AppDynamics compatibility impact. "
        "Returns performance score 0-100 with per-component downtime estimates."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]}
        },
        "required": ["environment"]
    }
}

SCORE_APPROVAL_TOOL = {
    "name": "score_change_advisory",
    "description": (
        "Assess change management readiness — RFC, CAB, SoD, approval chain. "
        "Returns approval score 0-100 with pre-patch checklist and blockers."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]}
        },
        "required": ["environment"]
    }
}

REQUEST_APPROVAL_TOOL = {
    "name": "request_human_approval",
    "description": (
        "HITL gate: pause execution and request human approval. "
        "Use for UAT (Change Manager) and PROD (dual: L1 Technical + L2 Senior Manager). "
        "Returns approval decision and reason."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "environment":  {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]},
            "overall_score": {"type": "integer", "description": "Computed overall risk score"},
            "overall_level": {"type": "string",  "description": "CRITICAL/HIGH/MEDIUM/LOW"},
            "approval_tier": {
                "type": "string",
                "enum": ["L1", "L2", "CHANGE_MANAGER"],
                "description": "Which approval level to request"
            },
            "summary": {"type": "string", "description": "Brief patch summary for approver"}
        },
        "required": ["environment", "overall_score", "overall_level", "approval_tier", "summary"]
    }
}

GENERATE_REPORT_TOOL = {
    "name": "generate_report",
    "description": "Generate Markdown and PDF executive report from completed assessment.",
    "input_schema": {
        "type": "object",
        "properties": {
            "environment": {"type": "string", "enum": ["DEV", "SIT", "UAT", "PROD"]},
            "format": {
                "type": "string",
                "enum": ["markdown", "pdf", "both"],
                "default": "both"
            }
        },
        "required": ["environment"]
    }
}

WRITE_AUDIT_TOOL = {
    "name": "write_audit_entry",
    "description": "Append a compliance audit trail entry to workspace/audit_trail.log.",
    "input_schema": {
        "type": "object",
        "properties": {
            "action":      {"type": "string"},
            "environment": {"type": "string"},
            "status":      {"type": "string"},
            "risk_score":  {"type": "integer"},
            "notes":       {"type": "string"}
        },
        "required": ["action", "environment", "status"]
    }
}

# All tools available to the orchestrator
ORCHESTRATOR_TOOLS = [
    SCAN_TOOL,
    DEPENDENCY_TOOL,
    SCORE_DEPENDENCY_TOOL,
    SCORE_CVE_TOOL,
    SCORE_COMPLIANCE_TOOL,
    SCORE_PERFORMANCE_TOOL,
    SCORE_APPROVAL_TOOL,
    REQUEST_APPROVAL_TOOL,
    GENERATE_REPORT_TOOL,
    WRITE_AUDIT_TOOL,
]

# Tools for individual specialist agents (subset — no approval/report)
SPECIALIST_TOOLS = [
    SCAN_TOOL,
    DEPENDENCY_TOOL,
]


# ── Tool Handlers ─────────────────────────────────────────────────────────────

def _run_script(script: str, args: list[str]) -> dict:
    """Run a Python script as subprocess, return parsed JSON output or error."""
    py = sys.executable
    script_path = Path(f"scripts/{script}")
    if not script_path.exists():
        return {"error": f"Script not found: {script_path}"}
    result = subprocess.run(
        [py, str(script_path)] + args,
        capture_output=True, text=True, cwd="."
    )
    if result.returncode != 0:
        return {"error": result.stderr[:500]}
    return {"status": "ok", "output": result.stdout}


def handle_scan_middleware(inp: dict) -> dict:
    env  = inp.get("environment", "DEV")
    mode = inp.get("mode", "demo")
    result = _run_script("scan_middleware.py", [
        "--env", env, "--mode", mode,
        "--output", "workspace/current_state.json"
    ])
    if "error" in result:
        return result
    # Count components from written file
    try:
        import json as _json
        with open("workspace/current_state.json") as f:
            state = _json.load(f)
        n = len(state.get("components", []))
        cves = sum(len(c.get("open_cves", [])) for c in state.get("components", []))
        return {
            "status": "ok",
            "components_found": n,
            "total_cves": cves,
            "output_path": "workspace/current_state.json"
        }
    except Exception as e:
        return {"status": "ok", "note": str(e)}


def handle_map_dependencies(_inp: dict) -> dict:
    result = _run_script("check_dependencies.py", [
        "--input",  "workspace/current_state.json",
        "--output", "workspace/dependencies.json"
    ])
    if "error" in result:
        return result
    try:
        import json as _json
        with open("workspace/dependencies.json") as f:
            deps = _json.load(f)
        meta = deps.get("metadata", {})
        return {
            "status": "ok",
            "relationships":    meta.get("relationship_count", 0),
            "circular_deps":    meta.get("circular_dependencies_found", 0),
            "spofs":            meta.get("single_points_of_failure", 0),
            "patch_order":      deps.get("recommended_patch_order", []),
            "parallel_groups":  len(deps.get("parallel_execution_groups", [])),
        }
    except Exception as e:
        return {"status": "ok", "note": str(e)}


def _compute_scores_from_state(env: str) -> dict:
    """
    Compute all 5 agent scores from current_state.json.
    In production, each scorer would be a separate specialist agent call.
    Here we compute deterministically for speed; the SDK parallel pattern
    in parallel_agents.py shows how to call real Claude agents instead.
    """
    import json as _json, datetime as _dt
    try:
        with open("workspace/current_state.json") as f:
            state = _json.load(f)
        components = state.get("components", [])
    except FileNotFoundError:
        return {"error": "Run scan_middleware first"}

    today = _dt.date.today()

    # CVE/Risk scoring
    total_cves = sum(len(c.get("open_cves", [])) for c in components)
    critical_cves = sum(1 for c in components
                        for v in c.get("open_cves", []) if v.get("severity") == "CRITICAL")
    high_cves = sum(1 for c in components
                    for v in c.get("open_cves", []) if v.get("severity") == "HIGH")
    has_exploit = any(v.get("exploit_available")
                      for c in components for v in c.get("open_cves", []))
    max_cvss = max((v.get("cvss_score", 0)
                    for c in components for v in c.get("open_cves", [])), default=0.0)
    env_mult = {"PROD": 1.2, "UAT": 1.0, "SIT": 0.9, "DEV": 0.7}.get(env, 1.0)

    risk_score = min(100, int(
        (critical_cves * 40 + high_cves * 20 + (total_cves - critical_cves - high_cves) * 10)
        * env_mult + (15 if has_exploit else 0)
    ))

    # Compliance scoring — RBI SLA
    rbi_breaches = []
    for comp in components:
        for v in comp.get("open_cves", []):
            pub = v.get("published_date")
            sev = v.get("severity")
            sla = {"CRITICAL": 30, "HIGH": 45, "MEDIUM": 90}.get(sev, 90)
            if pub:
                try:
                    age = (_dt.date.today() - _dt.date.fromisoformat(pub)).days
                    if age > sla:
                        rbi_breaches.append({
                            "component": comp["name"], "cve_id": v["cve_id"],
                            "days_overdue": age - sla, "sla_days": sla
                        })
                except Exception:
                    pass
    pci_comps = [c["name"] for c in components if c.get("is_payment_path")]
    comp_score = min(100, int(
        len(rbi_breaches) * 28 + (20 if pci_comps and env == "PROD" else 0)
    ))

    # Dependency scoring
    payment_count = sum(1 for c in components if c.get("is_payment_path"))
    clustered_count = sum(1 for c in components if c.get("is_clustered"))
    dep_score = min(100, int(
        len(components) * 7 + payment_count * 12 + clustered_count * 5
    ))

    # Performance scoring
    downtime = sum(
        45 if c.get("component_type") == "websphere" else
        30 if c.get("component_type") in ("weblogic", "documentum") else
        15 if c.get("component_type") == "tomcat" else 5
        for c in components
    )
    perf_score = min(100, int(downtime * 0.6 * env_mult))

    # Approval scoring
    appr_score = min(100, int(
        (40 if env in ("UAT", "PROD") else 10) +
        (20 if critical_cves > 0 else 0) +
        (15 if not any(c.get("last_patch_cr") for c in components) else 0)
    ))

    def level(s):
        return "CRITICAL" if s >= 86 else "HIGH" if s >= 61 else "MEDIUM" if s >= 31 else "LOW"

    return {
        "dependency": {
            "score": dep_score, "level": level(dep_score),
            "top_risks": [
                f"{payment_count} components in payment path",
                f"{clustered_count} clustered components require coordinated patching",
            ],
            "safe_patch_order": [c["name"] for c in components],
            "findings": f"Analysed {len(components)} components with {payment_count} in payment path."
        },
        "risk": {
            "score": risk_score, "level": level(risk_score),
            "cve_count": total_cves, "highest_cvss": max_cvss,
            "eol_components": [c["name"] for c in components if c.get("eol")],
            "findings": (f"{total_cves} open CVEs. Critical: {critical_cves}. "
                         f"Max CVSS: {max_cvss:.1f}."
                         + (" Public exploits available." if has_exploit else ""))
        },
        "compliance": {
            "score": comp_score, "level": level(comp_score),
            "rbi_sla_breaches": rbi_breaches,
            "pci_components": pci_comps,
            "findings": (f"RBI SLA: {len(rbi_breaches)} breach(es). "
                         f"PCI scope: {len(pci_comps)} components.")
        },
        "performance": {
            "score": perf_score, "level": level(perf_score),
            "total_estimated_downtime_minutes": downtime,
            "jvm_changes_required": any(
                c.get("jdk_version") for c in components
                if c.get("component_type") in ("tomcat", "websphere", "weblogic")
            ),
            "appdynamics_compatible": True,
            "high_impact_components": [
                c["name"] for c in components
                if c.get("component_type") in ("websphere", "weblogic", "documentum")
            ],
            "findings": f"Total estimated downtime: {downtime} min."
        },
        "approval": {
            "score": appr_score, "level": level(appr_score),
            "rfc_required": env in ("UAT", "PROD"),
            "cab_required": env == "PROD",
            "dual_approval_required": env == "PROD",
            "blockers": (["ServiceNow RFC required", "Rollback plan required",
                          "Pre-patch backup required"] if env == "PROD" else []),
            "findings": (f"Change management for {env}: "
                         f"{'RFC + CAB + Dual Approval' if env == 'PROD' else 'RFC required' if env == 'UAT' else 'No formal approval'}.")
        },
        "_metadata": {
            "generated_at": _dt.datetime.now().isoformat(),
            "environment": env,
            "note": "Scores computed by SDK agent handlers. "
                    "Replace with parallel_agents.py for full LLM-scored analysis."
        }
    }


def handle_score_dependency(inp: dict) -> dict:
    scores = _compute_scores_from_state(inp.get("environment", "DEV"))
    if "error" in scores:
        return scores
    return scores["dependency"]


def handle_score_cve(inp: dict) -> dict:
    scores = _compute_scores_from_state(inp.get("environment", "DEV"))
    if "error" in scores:
        return scores
    return scores["risk"]


def handle_score_compliance(inp: dict) -> dict:
    scores = _compute_scores_from_state(inp.get("environment", "DEV"))
    if "error" in scores:
        return scores
    return scores["compliance"]


def handle_score_performance(inp: dict) -> dict:
    scores = _compute_scores_from_state(inp.get("environment", "DEV"))
    if "error" in scores:
        return scores
    return scores["performance"]


def handle_score_approval(inp: dict) -> dict:
    scores = _compute_scores_from_state(inp.get("environment", "DEV"))
    if "error" in scores:
        return scores
    return scores["approval"]


def handle_request_approval(inp: dict) -> dict:
    """
    HITL Gate — displays approval prompt and waits for operator input.
    Returns {"decision": "APPROVE"|"ABORT", "approver": str}
    """
    from sdk_agents.hitl import hitl_gate
    return hitl_gate(inp)


def handle_generate_report(inp: dict) -> dict:
    env    = inp.get("environment", "DEV")
    fmt    = inp.get("format", "both")
    result = _run_script("generate_report.py", [
        "--env", env,
        "--format", fmt,
        "--input",  "workspace/current_state.json",
        "--scores", "workspace/agent_scores.json",
    ])
    return result


def handle_write_audit(inp: dict) -> dict:
    import datetime as _dt
    ts = _dt.datetime.now().isoformat()
    lines = [
        f"[{ts}] ACTION={inp.get('action')} ENV={inp.get('environment')} "
        f"USER={os.getenv('USERNAME') or os.getenv('USER') or 'system'}",
        f"  STATUS={inp.get('status')}",
    ]
    if inp.get("risk_score") is not None:
        lines.append(f"  RISK_SCORE={inp['risk_score']}/100")
    if inp.get("notes"):
        lines.append(f"  NOTES={inp['notes']}")
    lines.append("---")
    entry = "\n".join(lines) + "\n"

    audit_path = Path("workspace/audit_trail.log")
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with open(audit_path, "a", encoding="utf-8") as f:
        f.write(entry)

    return {"status": "ok", "logged_to": str(audit_path)}


# ── Dispatch Table ─────────────────────────────────────────────────────────────
# Maps tool name → handler function

TOOL_HANDLERS: dict[str, Any] = {
    "scan_middleware":        handle_scan_middleware,
    "map_dependencies":       handle_map_dependencies,
    "score_dependency_risk":  handle_score_dependency,
    "score_cve_risk":         handle_score_cve,
    "score_compliance":       handle_score_compliance,
    "score_performance_impact": handle_score_performance,
    "score_change_advisory":  handle_score_approval,
    "request_human_approval": handle_request_approval,
    "generate_report":        handle_generate_report,
    "write_audit_entry":      handle_write_audit,
}


def dispatch(tool_name: str, tool_input: dict) -> str:
    """
    Call the handler for tool_name and return JSON string for tool_result.
    This is the function called inside the PRAL loop when stop_reason == 'tool_use'.
    """
    handler = TOOL_HANDLERS.get(tool_name)
    if handler is None:
        result = {"error": f"Unknown tool: {tool_name}"}
    else:
        try:
            result = handler(tool_input)
        except Exception as e:
            result = {"error": str(e)}
    return json.dumps(result, default=str)
