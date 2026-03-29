#!/usr/bin/env python3
"""
demo_run.py — MAMP Full Pipeline Demo Runner (Windows Compatible)

Runs the complete MAMP pipeline WITHOUT needing Claude Code installed.
Demonstrates all Python components working end-to-end.

Usage:
  python demo_run.py              # Run full pipeline (PROD environment)
  python demo_run.py --env DEV    # Run for DEV environment
  python demo_run.py --env SIT    # Run for SIT environment
  python demo_run.py --step scan  # Run only specific step

Steps:
  scan       - scan_middleware.py  → workspace/current_state.json
  deps       - check_dependencies.py → workspace/dependencies.json
  report     - generate_report.py → workspace/PATCH-REPORT-*.md + .pdf

Author: Karthi | Banking IT & Middleware Automation
"""

import argparse
import subprocess
import sys
import os
import json
from pathlib import Path
import datetime


def banner(title: str, width: int = 60):
    line = "━" * width
    print(f"\n{line}")
    print(f"  {title}")
    print(f"{line}")


def run_step(cmd: list, step_name: str, capture: bool = False):
    """Run a command, show output, return success status."""
    print(f"\n[{step_name}] Running: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture,
            text=True,
            check=False
        )
        if capture and result.stdout:
            print(result.stdout)
        if result.returncode != 0:
            if capture and result.stderr:
                print(f"[ERROR] {result.stderr}")
            return False
        return True
    except FileNotFoundError as e:
        print(f"[ERROR] Command not found: {e}")
        return False


def create_demo_scores(env: str, components: list) -> dict:
    """
    Create realistic agent_scores.json simulating what Claude Code
    parallel subagents would produce after analyzing current_state.json.
    
    In production, this file is written by the 5 parallel subagents
    (patch-dependency.md, patch-risk.md, etc.) when Claude Code runs /patch audit.
    This demo simulates those agent outputs for testing the Python layer.
    """
    
    # Calculate realistic scores based on actual component data
    total_cves = sum(len(c.get("open_cves", [])) for c in components)
    critical_cves = sum(
        1 for c in components
        for cve in c.get("open_cves", [])
        if cve.get("severity") == "CRITICAL"
    )
    high_cves = sum(
        1 for c in components
        for cve in c.get("open_cves", [])
        if cve.get("severity") == "HIGH"
    )
    max_cvss = max(
        (cve.get("cvss_score", 0) for c in components for cve in c.get("open_cves", [])),
        default=0.0
    )
    payment_path_count = sum(1 for c in components if c.get("is_payment_path"))
    
    # Calculate last-patch age for compliance
    today = datetime.date.today()
    oldest_patch_days = 0
    rbi_breaches = []
    for comp in components:
        last_patched = comp.get("last_patched")
        if last_patched:
            try:
                patch_date = datetime.date.fromisoformat(last_patched)
                days_since = (today - patch_date).days
                if days_since > oldest_patch_days:
                    oldest_patch_days = days_since
                
                for cve in comp.get("open_cves", []):
                    severity = cve.get("severity")
                    sla = 30 if severity == "CRITICAL" else 45 if severity == "HIGH" else 90
                    pub_date_str = cve.get("published_date")
                    if pub_date_str:
                        pub_date = datetime.date.fromisoformat(pub_date_str)
                        cve_age = (today - pub_date).days
                        if cve_age > sla:
                            rbi_breaches.append({
                                "component": comp["name"],
                                "cve_id": cve["cve_id"],
                                "days_overdue": cve_age - sla,
                                "sla_days": sla
                            })
            except (ValueError, TypeError):
                pass
    
    # Risk score: heavier penalty for PROD payment-path critical CVEs
    env_multiplier = {"PROD": 1.2, "UAT": 1.0, "SIT": 0.9, "DEV": 0.7}.get(env, 1.0)
    
    risk_score = min(100, int(
        (critical_cves * 40 + high_cves * 20 + (total_cves - critical_cves - high_cves) * 10)
        * env_multiplier
    ))
    
    compliance_score = min(100, int(
        len(rbi_breaches) * 30 +
        (oldest_patch_days // 30) * 10 +
        (payment_path_count * 5 if env == "PROD" else 0)
    ))
    
    dep_score = min(100, int(
        len(components) * 8 +
        sum(5 for c in components if c.get("is_clustered")) +
        (20 if payment_path_count > 2 else 0)
    ))
    
    perf_score = min(100, int(
        sum(
            30 if c.get("component_type") in ("websphere", "weblogic", "documentum") else
            15 if c.get("component_type") == "tomcat" else 5
            for c in components
        ) * (1.2 if env == "PROD" else 0.8)
    ))
    
    approval_score = min(100, int(
        (40 if env in ("UAT", "PROD") else 10) +
        (25 if critical_cves > 0 else 0) +
        (15 if not any(c.get("last_patch_cr") for c in components) else 0)
    ))
    
    scores = {
        "dependency": {
            "score": dep_score,
            "level": _level(dep_score),
            "top_risks": [
                f"Payment path components: {payment_path_count} components in payment flow",
                f"Cluster dependencies: {sum(1 for c in components if c.get('is_clustered'))} clustered components",
                "Cross-server dependencies detected requiring coordinated patching"
            ],
            "safe_patch_order": [c["name"] for c in components
                                  if not c.get("is_payment_path")] +
                                 [c["name"] for c in components
                                  if c.get("is_payment_path")],
            "circular_dependencies": [],
            "single_points_of_failure": [c["name"] for c in components
                                          if not c.get("is_clustered") and c.get("is_payment_path")],
            "findings": f"Analyzed {len(components)} components with {sum(len(c.get('connected_apps', [])) for c in components)} application connections."
        },
        "risk": {
            "score": risk_score,
            "level": _level(risk_score),
            "cve_count": total_cves,
            "highest_cvss": max_cvss,
            "eol_components": [c["name"] for c in components if c.get("eol")],
            "breaking_changes": [],
            "findings": f"Found {total_cves} open CVEs across {len(components)} components. "
                        f"Critical CVEs: {critical_cves}. Highest CVSS: {max_cvss}. "
                        f"{'⚠ Public exploits available for some CVEs.' if any(cve.get('exploit_available') for c in components for cve in c.get('open_cves', [])) else ''}"
        },
        "compliance": {
            "score": compliance_score,
            "level": _level(compliance_score),
            "rbi_sla_breaches": rbi_breaches[:5],   # Top 5
            "missing_documentation": ["Pre-patch health baseline"] if env == "PROD" else [],
            "pci_components": [c["name"] for c in components if c.get("is_payment_path")],
            "blackout_conflicts": [],
            "findings": f"RBI SLA assessment: {len(rbi_breaches)} breach(es) found. "
                        f"PCI-DSS scope: {sum(1 for c in components if c.get('is_payment_path'))} components."
        },
        "performance": {
            "score": perf_score,
            "level": _level(perf_score),
            "total_estimated_downtime_minutes": sum(
                45 if c.get("component_type") == "websphere" else
                30 if c.get("component_type") in ("weblogic", "documentum") else
                10 if c.get("component_type") == "tomcat" else 5
                for c in components
            ),
            "jvm_changes_required": any(
                c.get("jdk_version") for c in components
                if c.get("component_type") in ("tomcat", "websphere", "weblogic")
            ),
            "appdynamics_compatible": all(
                c.get("appdynamics_agent") for c in components
                if c.get("component_type") in ("tomcat", "websphere", "weblogic")
            ),
            "high_impact_components": [
                c["name"] for c in components
                if c.get("component_type") in ("websphere", "weblogic", "documentum")
            ],
            "findings": f"Estimated total maintenance window: "
                        f"{sum(45 if c.get('component_type') == 'websphere' else 30 if c.get('component_type') in ('weblogic', 'documentum') else 10 for c in components)} minutes."
        },
        "approval": {
            "score": approval_score,
            "level": _level(approval_score),
            "rfc_required": env in ("UAT", "PROD"),
            "cab_required": env == "PROD",
            "dual_approval_required": env == "PROD",
            "blockers": [
                "ServiceNow RFC must be raised before execution",
                "Rollback plan must be documented in workspace/",
                "Pre-patch backup must be verified"
            ] if env == "PROD" else [],
            "checklist_path": f"workspace/PRE-PATCH-CHECKLIST-{env}.md",
            "findings": f"Change management requirements for {env}: "
                        f"{'RFC + CAB + Dual Approval required.' if env == 'PROD' else 'RFC required.' if env == 'UAT' else 'No formal approval required.'}"
        },
        "_metadata": {
            "generated_at": datetime.datetime.now().isoformat(),
            "generated_by": "demo_run.py (simulated agent outputs)",
            "environment": env,
            "note": "In production, these scores are written by Claude Code parallel subagents"
        }
    }
    
    return scores


def _level(score: int) -> str:
    if score >= 86: return "CRITICAL"
    if score >= 61: return "HIGH"
    if score >= 31: return "MEDIUM"
    return "LOW"


def main():
    parser = argparse.ArgumentParser(
        description="MAMP Demo Runner — Tests full pipeline without Claude Code",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python demo_run.py                    # Full pipeline, PROD environment
  python demo_run.py --env DEV          # Full pipeline, DEV environment
  python demo_run.py --env SIT          # Full pipeline, SIT environment
  python demo_run.py --step scan        # Scan only
  python demo_run.py --step report      # Report only (needs prior scan)
  python demo_run.py --no-pdf           # Skip PDF generation
        """
    )
    parser.add_argument("--env", default="PROD",
                        choices=["DEV", "SIT", "UAT", "PROD"],
                        help="Target environment (default: PROD)")
    parser.add_argument("--step", default="all",
                        choices=["all", "scan", "deps", "scores", "report"],
                        help="Run specific step only (default: all)")
    parser.add_argument("--no-pdf", action="store_true",
                        help="Skip PDF generation (use if reportlab not installed)")
    
    args = parser.parse_args()
    
    banner(f"MAMP — Multi-Agent Middleware Automation Platform")
    print(f"  Environment : {args.env}")
    print(f"  Step        : {args.step}")
    print(f"  PDF Output  : {'Disabled' if args.no_pdf else 'Enabled'}")
    
    Path("workspace").mkdir(exist_ok=True)
    
    python = sys.executable
    
    # ── Step 1: Scan ──────────────────────────────────────────────
    if args.step in ("all", "scan"):
        banner(f"STEP 1 — Middleware Scanner")
        ok = run_step(
            [python, "scripts/scan_middleware.py",
             "--env", args.env, "--mode", "demo",
             "--output", "workspace/current_state.json"],
            "SCAN"
        )
        if not ok:
            print("\n[FATAL] Scan failed. Aborting.")
            sys.exit(1)
    
    # ── Step 2: Dependencies ──────────────────────────────────────
    if args.step in ("all", "deps"):
        banner(f"STEP 2 — Dependency Mapper")
        ok = run_step(
            [python, "scripts/check_dependencies.py",
             "--input", "workspace/current_state.json",
             "--output", "workspace/dependencies.json"],
            "DEPS"
        )
        if not ok:
            print("\n[WARN] Dependency mapping failed. Continuing without dependency data.")
    
    # ── Step 3: Simulate Agent Scores ────────────────────────────
    if args.step in ("all", "scores"):
        banner(f"STEP 3 — Simulating Agent Scores")
        print("[INFO] In Claude Code, this step is performed by 5 parallel subagents:")
        print("       agents/patch-dependency.md  → dependency risk score")
        print("       agents/patch-risk.md         → CVE & version risk score")
        print("       agents/patch-compliance.md   → banking compliance score")
        print("       agents/patch-performance.md  → performance impact score")
        print("       agents/patch-approval.md     → change advisory score")
        print("\n[INFO] Generating simulated scores from current_state.json...")
        
        current_state_path = Path("workspace/current_state.json")
        if not current_state_path.exists():
            print("[ERROR] Run scan step first")
            sys.exit(1)
        
        with open(current_state_path, encoding="utf-8") as f:
            state = json.load(f)
        
        scores = create_demo_scores(args.env, state.get("components", []))
        
        scores_path = Path("workspace/agent_scores.json")
        with open(scores_path, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2)
        
        print(f"\n[SCORES] Agent score summary for {args.env}:")
        print(f"  Dependency Analysis   : {scores['dependency']['score']}/100 [{scores['dependency']['level']}]")
        print(f"  CVE & Version Risk    : {scores['risk']['score']}/100 [{scores['risk']['level']}]")
        print(f"  Banking Compliance    : {scores['compliance']['score']}/100 [{scores['compliance']['level']}]")
        print(f"  Performance Impact    : {scores['performance']['score']}/100 [{scores['performance']['level']}]")
        print(f"  Change Advisory       : {scores['approval']['score']}/100 [{scores['approval']['level']}]")
        
        # Calculate weighted overall
        overall = round(
            scores["dependency"]["score"] * 0.30 +
            scores["risk"]["score"] * 0.25 +
            scores["compliance"]["score"] * 0.20 +
            scores["performance"]["score"] * 0.15 +
            scores["approval"]["score"] * 0.10
        )
        print(f"\n  {'='*45}")
        print(f"  OVERALL RISK SCORE    : {overall}/100 [{_level(overall)}]")
        print(f"  {'='*45}")
        print(f"\n[INFO] Scores written to: workspace/agent_scores.json")
    
    # ── Step 4: Generate Report ───────────────────────────────────
    if args.step in ("all", "report"):
        banner(f"STEP 4 — Report Generator")
        
        report_format = "markdown" if args.no_pdf else "both"
        
        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M")
        base = f"workspace/PATCH-REPORT-{args.env}-{ts}"
        
        ok = run_step(
            [python, "scripts/generate_report.py",
             "--input", "workspace/current_state.json",
             "--scores", "workspace/agent_scores.json",
             "--dependencies", "workspace/dependencies.json",
             "--env", args.env,
             "--format", report_format,
             "--output", base],
            "REPORT"
        )
        
        if ok:
            print(f"\n[OUTPUT] Reports generated:")
            print(f"  Markdown : {base}.md")
            if not args.no_pdf:
                print(f"  PDF      : {base}.pdf")
        else:
            print("[WARN] Report generation had issues. Check errors above.")
    
    # ── Summary ───────────────────────────────────────────────────
    banner("Pipeline Complete")
    print(f"  Environment : {args.env}")
    print(f"  Output dir  : workspace/")
    print(f"\n  Files generated:")
    
    for f in sorted(Path("workspace").glob("*")):
        size_kb = f.stat().st_size // 1024
        print(f"    {f.name:<45} ({size_kb:>4} KB)")
    
    print(f"\n  Next steps with Claude Code:")
    print(f"    1. Run: install.bat")
    print(f"    2. Open: claude")
    print(f"    3. Type: /patch audit {args.env}")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
