#!/usr/bin/env python3
"""
generate_report.py — Executive Patch Assessment Report Generator
MAMP: Multi-Agent Middleware Automation Platform

Generates professional Markdown and PDF reports from agent assessment outputs.
PDF generation requires: pip install reportlab

Usage:
  python scripts/generate_report.py --input workspace/current_state.json \
         --scores workspace/agent_scores.json --env PROD \
         --format markdown --output workspace/PATCH-REPORT-PROD-20241201.md

  python scripts/generate_report.py --input workspace/current_state.json \
         --scores workspace/agent_scores.json --env PROD \
         --format pdf --output workspace/PATCH-REPORT-PROD-20241201.pdf

  python scripts/generate_report.py --input workspace/current_state.json \
         --scores workspace/agent_scores.json --env PROD \
         --format both  # generates both .md and .pdf

Author: Karthi | Banking IT & Middleware Automation
"""

import argparse
import json
import datetime
import os
import sys
from pathlib import Path
from typing import Optional


# ─── Score Aggregation ─────────────────────────────────────────────────────────

WEIGHTS = {
    "dependency":  0.30,
    "risk":        0.25,
    "compliance":  0.20,
    "performance": 0.15,
    "approval":    0.10,
}

def get_risk_level(score: float) -> str:
    if score >= 86: return "CRITICAL"
    if score >= 61: return "HIGH"
    if score >= 31: return "MEDIUM"
    return "LOW"

def get_risk_emoji(level: str) -> str:
    return {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(level, "⚪")

def calculate_overall_score(scores: dict) -> float:
    total = 0.0
    for key, weight in WEIGHTS.items():
        agent_data = scores.get(key, {})
        score = agent_data.get("score", 0)
        total += score * weight
    return round(total)


# ─── Markdown Report ───────────────────────────────────────────────────────────

def generate_markdown_report(state: dict, scores: dict, env: str,
                              dependencies: Optional[dict] = None) -> str:
    """Generate comprehensive Markdown report from agent outputs."""
    
    components = state.get("components", [])
    scan_meta = state.get("scan_metadata", {})
    overall_score = calculate_overall_score(scores)
    overall_level = get_risk_level(overall_score)
    emoji = get_risk_emoji(overall_level)
    
    now = datetime.datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d %H:%M")
    
    lines = []
    
    # ── Header ──
    lines += [
        f"# Middleware Patch Assessment Report",
        f"## Environment: {env.upper()}",
        f"",
        f"| | |",
        f"|---|---|",
        f"| Generated | {timestamp_str} |",
        f"| Environment | {env.upper()} |",
        f"| Components Assessed | {len(components)} |",
        f"| Scanned By | {scan_meta.get('scanned_by', 'system')} |",
        f"| Report Status | FINAL |",
        f"",
        f"---",
        f"",
    ]
    
    # ── Executive Summary ──
    lines += [
        f"## Executive Summary",
        f"",
        f"```",
        f"┌─────────────────────────────────────────────────────┐",
        f"│           OVERALL PATCH RISK SCORE                  │",
        f"│                                                     │",
        f"│   {emoji}  {overall_score}/100  [{overall_level}]                          │",
        f"│                                                     │",
        f"│   {'█' * (overall_score // 5)}{'░' * (20 - overall_score // 5)}  │",
        f"└─────────────────────────────────────────────────────┘",
        f"```",
        f"",
    ]
    
    # Score breakdown table
    lines += [
        f"### Score Breakdown by Dimension",
        f"",
        f"| Dimension | Score | Level | Weight |",
        f"|-----------|-------|-------|--------|",
    ]
    
    dimension_labels = {
        "dependency":  "Dependency Chain Analysis",
        "risk":        "CVE & Version Risk",
        "compliance":  "Banking Compliance",
        "performance": "Performance Impact",
        "approval":    "Change Advisory Readiness",
    }
    
    for key, label in dimension_labels.items():
        agent_data = scores.get(key, {})
        score = agent_data.get("score", 0)
        level = get_risk_level(score)
        emoji_s = get_risk_emoji(level)
        weight = int(WEIGHTS[key] * 100)
        lines.append(f"| {label} | {score}/100 | {emoji_s} {level} | {weight}% |")
    
    lines += [
        f"| **OVERALL** | **{overall_score}/100** | **{emoji} {overall_level}** | 100% |",
        f"",
    ]
    
    # ── Top Findings ──
    lines += [
        f"---",
        f"",
        f"## Critical Findings",
        f"",
    ]
    
    all_risks = []
    for key in ["risk", "compliance", "dependency"]:
        agent_data = scores.get(key, {})
        for risk in agent_data.get("top_risks", []):
            all_risks.append(f"- {risk}")
        
        cve_count = agent_data.get("cve_count")
        if cve_count and cve_count > 0:
            all_risks.append(
                f"- **{cve_count} open CVEs** (highest CVSS: {agent_data.get('highest_cvss', 'N/A')})"
            )
        
        for breach in agent_data.get("rbi_sla_breaches", []):
            all_risks.append(
                f"- **RBI SLA BREACH**: {breach.get('component')} is "
                f"{breach.get('days_overdue')} days overdue for patching"
            )
        
        for spof in agent_data.get("single_points_of_failure", []):
            all_risks.append(f"- **SPOF**: {spof} is a single point of failure with no redundancy")
    
    if all_risks:
        lines += list(set(all_risks))[:10]  # Top 10 unique findings
    else:
        lines.append("_No critical findings. Run /patch audit to generate agent analysis._")
    
    lines += ["", "---", ""]
    
    # ── Component Risk Matrix ──
    lines += [
        f"## Component Risk Matrix",
        f"",
        f"| Component | Type | Version | Latest | CVEs | Payment Path | Risk |",
        f"|-----------|------|---------|--------|------|-------------|------|",
    ]
    
    for comp in components:
        cve_count = len(comp.get("open_cves", []))
        max_cvss = max((c.get("cvss_score", 0) for c in comp.get("open_cves", [])), default=0)
        
        # Simple component-level risk heuristic
        comp_score = 0
        if cve_count > 0:
            comp_score += min(max_cvss * 8, 60)
        if comp.get("is_payment_path"):
            comp_score = min(comp_score + 15, 100)
        
        comp_level = get_risk_level(comp_score)
        comp_emoji = get_risk_emoji(comp_level)
        
        payment = "✓ YES" if comp.get("is_payment_path") else "No"
        cve_str = f"{cve_count} (max CVSS {max_cvss:.1f})" if cve_count else "None"
        
        lines.append(
            f"| {comp['name']} | {comp['component_type'].upper()} | "
            f"{comp['current_version']} | {comp['latest_version']} | "
            f"{cve_str} | {payment} | {comp_emoji} {comp_level} |"
        )
    
    lines += ["", "---", ""]
    
    # ── CVE Details ──
    all_cves = []
    for comp in components:
        for cve in comp.get("open_cves", []):
            all_cves.append({**cve, "component": comp["name"]})
    
    if all_cves:
        all_cves.sort(key=lambda x: x.get("cvss_score", 0), reverse=True)
        lines += [
            f"## Open CVE Details",
            f"",
            f"| CVE ID | Component | CVSS | Severity | Exploit Available | Days Open |",
            f"|--------|-----------|------|----------|-------------------|-----------|",
        ]
        
        for cve in all_cves:
            published = cve.get("published_date", "unknown")
            days_open = "N/A"
            if published and published != "unknown":
                try:
                    pub_date = datetime.datetime.strptime(published, "%Y-%m-%d")
                    days_open = str((datetime.datetime.now() - pub_date).days)
                except ValueError:
                    pass
            
            exploit = "⚠ YES" if cve.get("exploit_available") else "No"
            lines.append(
                f"| {cve['cve_id']} | {cve['component']} | "
                f"{cve.get('cvss_score', 'N/A')} | {cve.get('severity', 'N/A')} | "
                f"{exploit} | {days_open} |"
            )
        
        lines += ["", "---", ""]
    
    # ── Dependency Map (if available) ──
    if dependencies:
        patch_order = dependencies.get("recommended_patch_order", [])
        parallel_groups = dependencies.get("parallel_execution_groups", [])
        spofs = dependencies.get("single_points_of_failure", [])
        cycles = dependencies.get("circular_dependencies", [])
        
        lines += [
            f"## Dependency Analysis",
            f"",
        ]
        
        if cycles:
            lines += [
                f"### ⚠ Circular Dependencies Detected",
                f"",
            ]
            for cycle in cycles:
                lines.append(f"- {' → '.join(cycle)}")
            lines.append("")
        
        if spofs:
            lines += [
                f"### Single Points of Failure",
                f"",
            ]
            for spof in spofs:
                lines.append(f"- **{spof}** — no cluster redundancy detected")
            lines.append("")
        
        lines += [
            f"### Recommended Patch Sequence",
            f"",
            f"Execute in this order to respect dependencies:",
            f"",
        ]
        for i, comp_name in enumerate(patch_order, 1):
            lines.append(f"{i}. {comp_name}")
        
        lines += [""]
        
        if parallel_groups:
            lines += [
                f"### Parallel Execution Groups",
                f"",
                f"These groups can be patched simultaneously (different hosts, no deps):",
                f"",
            ]
            for i, group in enumerate(parallel_groups, 1):
                if len(group) > 1:
                    lines.append(f"**Group {i}** (parallel): {', '.join(group)}")
            lines.append("")
        
        lines += ["---", ""]
    
    # ── Compliance & Change Management ──
    approval_data = scores.get("approval", {})
    compliance_data = scores.get("compliance", {})
    
    lines += [
        f"## Compliance & Change Management",
        f"",
        f"| Requirement | Status |",
        f"|-------------|--------|",
        f"| ServiceNow RFC Required | {'✓ Required' if approval_data.get('rfc_required') else '—'} |",
        f"| CAB Approval Required | {'✓ Required' if approval_data.get('cab_required') else '—'} |",
        f"| Dual Approval Required | {'✓ Required' if approval_data.get('dual_approval_required') else '—'} |",
        f"| PCI-DSS Components | {', '.join(compliance_data.get('pci_components', [])) or 'None'} |",
        f"",
    ]
    
    blockers = approval_data.get("blockers", [])
    if blockers:
        lines += [
            f"### Blockers Before Execution",
            f"",
        ]
        for blocker in blockers:
            lines.append(f"- [ ] {blocker}")
        lines.append("")
    
    rbi_breaches = compliance_data.get("rbi_sla_breaches", [])
    if rbi_breaches:
        lines += [
            f"### RBI SLA Breaches — Immediate Action Required",
            f"",
            f"| Component | Days Overdue |",
            f"|-----------|-------------|",
        ]
        for breach in rbi_breaches:
            lines.append(f"| {breach.get('component')} | {breach.get('days_overdue')} days |")
        lines.append("")
    
    lines += ["---", ""]
    
    # ── Recommendations ──
    lines += [
        f"## Recommendations",
        f"",
    ]
    
    if overall_level == "CRITICAL":
        lines += [
            f"### 🔴 CRITICAL — Immediate Action Required",
            f"",
            f"1. Raise Emergency Change Request immediately",
            f"2. Escalate to CISO and IT Manager",
            f"3. Begin PROD patching within 24 hours for CVSS 9.0+ vulnerabilities",
            f"4. Place affected systems under enhanced monitoring",
            f"",
        ]
    elif overall_level == "HIGH":
        lines += [
            f"### 🟠 HIGH — Schedule Within 2 Weeks",
            f"",
            f"1. Raise Standard Change Request for CAB review",
            f"2. Schedule patch window within 14 days",
            f"3. Complete lower-environment patching and testing first",
            f"4. Ensure rollback plan is documented and tested",
            f"",
        ]
    elif overall_level == "MEDIUM":
        lines += [
            f"### 🟡 MEDIUM — Schedule Within 30 Days",
            f"",
            f"1. Include in next scheduled maintenance window",
            f"2. Raise Change Request via standard process",
            f"3. Test patches in DEV/SIT first",
            f"",
        ]
    else:
        lines += [
            f"### 🟢 LOW — No Immediate Action Required",
            f"",
            f"1. Monitor for new CVE disclosures",
            f"2. Include in quarterly maintenance review",
            f"",
        ]
    
    # ── Performance Impact Summary ──
    perf_data = scores.get("performance", {})
    if perf_data:
        total_downtime = perf_data.get("total_estimated_downtime_minutes", 0)
        lines += [
            f"## Performance & Downtime Planning",
            f"",
            f"- **Total Estimated Downtime**: {total_downtime} minutes",
            f"- **JVM Tuning Required**: {'Yes — review GC settings after upgrade' if perf_data.get('jvm_changes_required') else 'No'}",
            f"- **AppDynamics Compatibility**: {'⚠ Action Required' if not perf_data.get('appdynamics_compatible', True) else '✓ Compatible'}",
            f"",
        ]
        
        high_impact = perf_data.get("high_impact_components", [])
        if high_impact:
            lines.append(f"**High Impact Components** (longest downtime): {', '.join(high_impact)}")
            lines.append("")
    
    # ── Footer ──
    lines += [
        f"---",
        f"",
        f"_Report generated by MAMP — Multi-Agent Middleware Automation Platform_  ",
        f"_Classification: INTERNAL — Banking IT Operations_  ",
        f"_Generated: {timestamp_str}_",
    ]
    
    return "\n".join(lines)


# ─── PDF Report ────────────────────────────────────────────────────────────────

def generate_pdf_report(state: dict, scores: dict, env: str,
                         output_path: str,
                         dependencies: Optional[dict] = None):
    """Generate PDF report using ReportLab."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, PageBreak
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError:
        print("[ERROR] reportlab not installed.")
        print("[ERROR] Run: pip install reportlab")
        sys.exit(1)
    
    components = state.get("components", [])
    overall_score = calculate_overall_score(scores)
    overall_level = get_risk_level(overall_score)
    now = datetime.datetime.now()
    
    # Define colors
    NAVY      = colors.Color(0.122, 0.306, 0.471)
    BLUE      = colors.Color(0.180, 0.459, 0.714)
    RED       = colors.Color(0.773, 0.349, 0.067)
    ORANGE    = colors.Color(0.953, 0.600, 0.000)
    GREEN_COL = colors.Color(0.216, 0.522, 0.216)
    LIGHT_BG  = colors.Color(0.949, 0.953, 0.961)
    WHITE     = colors.white
    
    RISK_COLORS = {
        "CRITICAL": RED, "HIGH": ORANGE,
        "MEDIUM": ORANGE, "LOW": GREEN_COL
    }
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=1.5*cm, leftMargin=1.5*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"Middleware Patch Assessment — {env}",
        author="MAMP System",
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"],
                                  fontSize=22, textColor=NAVY,
                                  spaceAfter=6, fontName="Helvetica-Bold")
    
    h1_style = ParagraphStyle("H1", parent=styles["Heading1"],
                               fontSize=14, textColor=NAVY,
                               fontName="Helvetica-Bold", spaceBefore=16, spaceAfter=8)
    
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"],
                               fontSize=12, textColor=BLUE,
                               fontName="Helvetica-Bold", spaceBefore=12, spaceAfter=6)
    
    body_style = ParagraphStyle("Body", parent=styles["Normal"],
                                 fontSize=9, leading=14, spaceAfter=6)
    
    small_style = ParagraphStyle("Small", parent=styles["Normal"],
                                  fontSize=8, textColor=colors.grey)
    
    def colored_risk(level, score=None):
        color = RISK_COLORS.get(level, colors.black)
        text = f"{level}" if not score else f"{score}/100 — {level}"
        return Paragraph(f'<font color="#{color.hexval()[2:]}"><b>{text}</b></font>', body_style)
    
    story = []
    
    # ── Cover ──
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("MIDDLEWARE PATCH ASSESSMENT", title_style))
    story.append(Paragraph(f"Environment: <b>{env.upper()}</b>", h1_style))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY))
    story.append(Spacer(1, 0.3*cm))
    
    meta_data = [
        ["Generated", now.strftime("%Y-%m-%d %H:%M")],
        ["Environment", env.upper()],
        ["Components Assessed", str(len(components))],
        ["Report Classification", "INTERNAL — Banking IT Operations"],
    ]
    
    meta_table = Table(meta_data, colWidths=[4*cm, 10*cm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.grey),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.5*cm))
    
    # ── Overall Score ──
    story.append(Paragraph("Overall Patch Risk Score", h1_style))
    
    risk_color = RISK_COLORS.get(overall_level, colors.black)
    score_data = [[
        Paragraph(f'<font size="28"><b>{overall_score}</b></font><br/><font size="10">out of 100</font>',
                  ParagraphStyle("Score", parent=body_style, alignment=TA_CENTER)),
        Paragraph(f'<font color="#{risk_color.hexval()[2:]}" size="20"><b>{overall_level}</b></font><br/>'
                  f'<font size="9">Overall Risk Level</font>',
                  ParagraphStyle("Level", parent=body_style, alignment=TA_CENTER)),
    ]]
    
    score_table = Table(score_data, colWidths=[7*cm, 7*cm])
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), LIGHT_BG),
        ("BACKGROUND", (1, 0), (1, 0), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 1, NAVY),
        ("LINEAFTER", (0, 0), (0, 0), 1, NAVY),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 15),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 15),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 0.4*cm))
    
    # ── Score Breakdown Table ──
    story.append(Paragraph("Score Breakdown by Dimension", h2_style))
    
    dimension_labels = [
        ("dependency",  "Dependency Chain Analysis", "30%"),
        ("risk",        "CVE & Version Risk",        "25%"),
        ("compliance",  "Banking Compliance",         "20%"),
        ("performance", "Performance Impact",         "15%"),
        ("approval",    "Change Advisory Readiness",  "10%"),
    ]
    
    score_rows = [["Dimension", "Score", "Risk Level", "Weight"]]
    for key, label, weight in dimension_labels:
        agent_data = scores.get(key, {})
        score = agent_data.get("score", "N/A")
        level = get_risk_level(score) if isinstance(score, (int, float)) else "N/A"
        score_rows.append([label, f"{score}/100", level, weight])
    score_rows.append(["OVERALL", f"{overall_score}/100", overall_level, "100%"])
    
    breakdown_table = Table(score_rows, colWidths=[7*cm, 2.5*cm, 3.5*cm, 1.5*cm])
    breakdown_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), LIGHT_BG),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [WHITE, LIGHT_BG]),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ]))
    story.append(breakdown_table)
    story.append(Spacer(1, 0.5*cm))
    
    # ── Component Risk Matrix ──
    story.append(PageBreak())
    story.append(Paragraph("Component Risk Matrix", h1_style))
    
    comp_rows = [["Component", "Type", "Current Ver", "Latest Ver", "CVEs", "Payment", "Risk"]]
    for comp in components:
        cve_count = len(comp.get("open_cves", []))
        max_cvss = max((c.get("cvss_score", 0) for c in comp.get("open_cves", [])), default=0)
        comp_score = min(max_cvss * 8 + (15 if comp.get("is_payment_path") else 0), 100)
        comp_level = get_risk_level(comp_score)
        payment = "YES" if comp.get("is_payment_path") else "No"
        cve_str = f"{cve_count} ({max_cvss:.1f})" if cve_count else "None"
        
        comp_rows.append([
            comp["name"], comp["component_type"].upper(),
            comp["current_version"], comp["latest_version"],
            cve_str, payment, comp_level
        ])
    
    comp_table = Table(comp_rows, colWidths=[3.5*cm, 2*cm, 2.5*cm, 2.5*cm, 2*cm, 1.8*cm, 2.2*cm])
    comp_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("WORDWRAP", (0, 0), (-1, -1), True),
    ]))
    story.append(comp_table)
    story.append(Spacer(1, 0.5*cm))
    
    # ── Footer info ──
    story.append(HRFlowable(width="100%", thickness=1, color=NAVY))
    story.append(Paragraph(
        f"MAMP — Multi-Agent Middleware Automation Platform | INTERNAL | {now.strftime('%Y-%m-%d')}",
        small_style
    ))
    
    doc.build(story)
    print(f"[MAMP] ✓ PDF report generated: {output_path}")


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="MAMP Report Generator")
    parser.add_argument("--input", default="workspace/current_state.json")
    parser.add_argument("--scores", default="workspace/agent_scores.json")
    parser.add_argument("--dependencies", default="workspace/dependencies.json")
    parser.add_argument("--env", required=True, choices=["DEV", "SIT", "UAT", "PROD"])
    parser.add_argument("--format", default="both",
                        choices=["markdown", "pdf", "both"])
    parser.add_argument("--output", default=None,
                        help="Output path (auto-named if not specified)")
    
    args = parser.parse_args()
    
    # Load inputs
    with open(args.input, encoding="utf-8") as f:
        state = json.load(f)
    
    scores = {}
    if Path(args.scores).exists():
        with open(args.scores, encoding="utf-8") as f:
            scores = json.load(f)
    else:
        print(f"[WARN] Scores file not found: {args.scores}")
        print("[WARN] Generating report with demo scores...")
        # Demo scores for testing
        scores = {
            "dependency": {"score": 45, "level": "MEDIUM", "top_risks": ["Cross-server dependencies detected"]},
            "risk": {"score": 72, "level": "HIGH", "cve_count": 6, "highest_cvss": 9.1},
            "compliance": {"score": 60, "level": "MEDIUM", "rbi_sla_breaches": []},
            "performance": {"score": 40, "level": "MEDIUM", "total_estimated_downtime_minutes": 75},
            "approval": {"score": 35, "level": "MEDIUM", "rfc_required": True, "cab_required": True},
        }
    
    dependencies = None
    if Path(args.dependencies).exists():
        with open(args.dependencies, encoding="utf-8") as f:
            dependencies = json.load(f)
    
    # Auto-name output
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    base_name = args.output or f"workspace/PATCH-REPORT-{args.env}-{ts}"
    
    Path("workspace").mkdir(exist_ok=True)
    
    if args.format in ("markdown", "both"):
        md_path = base_name if base_name.endswith(".md") else base_name + ".md"
        md_content = generate_markdown_report(state, scores, args.env, dependencies)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"[MAMP] ✓ Markdown report: {md_path}")
    
    if args.format in ("pdf", "both"):
        pdf_path = base_name if base_name.endswith(".pdf") else base_name + ".pdf"
        if base_name.endswith(".md"):
            pdf_path = base_name.replace(".md", ".pdf")
        generate_pdf_report(state, scores, args.env, pdf_path, dependencies)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
