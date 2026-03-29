"""
models/mamp_models.py
MAMP v2 — Pydantic data contracts for all JSON inter-component boundaries.

Every JSON file in workspace/ is validated against these models at read/write time.
This is UC-9 from the Enhancement Guide: type-safe contracts eliminate runtime
surprises when agent output format drifts.

Usage:
    from models.mamp_models import ScanOutput, AgentScores, ComponentState

    state  = ScanOutput.model_validate_json(Path("workspace/current_state.json").read_text())
    scores = AgentScores.model_validate_json(Path("workspace/agent_scores.json").read_text())
    print(f"Overall: {scores.overall}/100 [{scores.overall_level}]")
"""

from __future__ import annotations
from pydantic import BaseModel, Field, field_validator, model_validator, computed_field
from typing import Optional, Literal
from datetime import datetime, date


# ── Enums ─────────────────────────────────────────────────────────────────────

RiskLevel  = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
EnvType    = Literal["DEV", "SIT", "UAT", "PROD"]
CompType   = Literal["apache", "tomcat", "websphere", "weblogic",
                     "documentum", "abinitio", "mq", "unknown"]
AuditStatus = Literal["started", "completed", "failed",
                       "pending_approval", "approved", "aborted"]


# ── CVE & Component ───────────────────────────────────────────────────────────

class CVEEntry(BaseModel):
    cve_id:            str
    cvss_score:        float = Field(ge=0.0, le=10.0)
    severity:          RiskLevel
    description:       str
    published_date:    str
    exploit_available: bool = False
    patch_available:   bool = True

    @computed_field
    @property
    def days_open(self) -> Optional[int]:
        try:
            pub = date.fromisoformat(self.published_date)
            return (date.today() - pub).days
        except (ValueError, TypeError):
            return None

    @computed_field
    @property
    def rbi_sla_days(self) -> int:
        """RBI mandated patching SLA in days."""
        return {"CRITICAL": 30, "HIGH": 45, "MEDIUM": 90, "LOW": 180}.get(self.severity, 90)

    @computed_field
    @property
    def rbi_sla_breached(self) -> bool:
        if self.days_open is None:
            return False
        return self.days_open > self.rbi_sla_days


class ComponentState(BaseModel):
    name:              str
    component_type:    CompType
    hostname:          str
    environment:       EnvType
    current_version:   str
    latest_version:    str
    config_path:       str
    last_patched:      Optional[str] = None
    last_patch_cr:     Optional[str] = None
    connected_apps:    list[str]      = []
    open_cves:         list[CVEEntry] = []
    is_clustered:      bool = False
    cluster_members:   list[str]      = []
    is_payment_path:   bool = False
    port:              Optional[int]  = None
    jdk_version:       Optional[str]  = None
    eol:               bool = False
    backup_available:  bool = False
    backup_path:       Optional[str]  = None
    appdynamics_agent: Optional[str]  = None
    servicenow_ci_id:  Optional[str]  = None

    @computed_field
    @property
    def highest_cvss(self) -> float:
        if not self.open_cves:
            return 0.0
        return max(c.cvss_score for c in self.open_cves)

    @computed_field
    @property
    def has_critical_cve(self) -> bool:
        return any(c.severity == "CRITICAL" for c in self.open_cves)

    @computed_field
    @property
    def has_rbi_breach(self) -> bool:
        return any(c.rbi_sla_breached for c in self.open_cves)

    @computed_field
    @property
    def days_since_patch(self) -> Optional[int]:
        if not self.last_patched:
            return None
        try:
            patched = date.fromisoformat(self.last_patched)
            return (date.today() - patched).days
        except (ValueError, TypeError):
            return None


class ScanMetadata(BaseModel):
    timestamp:       str
    environment:     EnvType
    mode:            str
    scanned_by:      str
    hostname:        str
    component_count: int


class ScanOutput(BaseModel):
    scan_metadata: ScanMetadata
    components:    list[ComponentState]

    @computed_field
    @property
    def total_cves(self) -> int:
        return sum(len(c.open_cves) for c in self.components)

    @computed_field
    @property
    def critical_cve_count(self) -> int:
        return sum(1 for c in self.components for v in c.open_cves if v.severity == "CRITICAL")

    @computed_field
    @property
    def payment_path_components(self) -> list[str]:
        return [c.name for c in self.components if c.is_payment_path]


# ── Agent Scores ──────────────────────────────────────────────────────────────

WEIGHTS: dict[str, float] = {
    "dependency":  0.30,
    "risk":        0.25,
    "compliance":  0.20,
    "performance": 0.15,
    "approval":    0.10,
}


def score_to_level(score: int) -> RiskLevel:
    if score >= 86: return "CRITICAL"
    if score >= 61: return "HIGH"
    if score >= 31: return "MEDIUM"
    return "LOW"


class RBIBreach(BaseModel):
    component:   str
    cve_id:      str
    days_overdue: int
    sla_days:    int


class AgentScore(BaseModel):
    score:    int = Field(ge=0, le=100)
    level:    Optional[RiskLevel] = None
    findings: str = ""

    # Allow extra fields from agent output (top_risks, cve_count, etc.)
    model_config = {"extra": "allow"}

    @model_validator(mode="after")
    def set_level(self) -> "AgentScore":
        if self.level is None:
            self.level = score_to_level(self.score)
        return self


class DependencyScore(AgentScore):
    top_risks:                list[str]  = []
    safe_patch_order:         list[str]  = []
    circular_dependencies:    list[list] = []
    single_points_of_failure: list[str]  = []


class RiskScore(AgentScore):
    cve_count:       int   = 0
    highest_cvss:    float = 0.0
    eol_components:  list[str] = []
    breaking_changes: list[str] = []


class ComplianceScore(AgentScore):
    rbi_sla_breaches:    list[RBIBreach] = []
    missing_documentation: list[str]     = []
    pci_components:        list[str]     = []
    blackout_conflicts:    list[str]     = []


class PerformanceScore(AgentScore):
    total_estimated_downtime_minutes: int  = 0
    jvm_changes_required:             bool = False
    appdynamics_compatible:           bool = True
    high_impact_components:           list[str] = []


class ApprovalScore(AgentScore):
    rfc_required:          bool = False
    cab_required:          bool = False
    dual_approval_required: bool = False
    blockers:              list[str] = []


class AgentScores(BaseModel):
    dependency:  AgentScore
    risk:        AgentScore
    compliance:  AgentScore
    performance: AgentScore
    approval:    AgentScore

    model_config = {"extra": "allow"}

    @computed_field
    @property
    def overall(self) -> int:
        return round(
            self.dependency.score  * WEIGHTS["dependency"]  +
            self.risk.score        * WEIGHTS["risk"]         +
            self.compliance.score  * WEIGHTS["compliance"]   +
            self.performance.score * WEIGHTS["performance"]  +
            self.approval.score    * WEIGHTS["approval"]
        )

    @computed_field
    @property
    def overall_level(self) -> RiskLevel:
        return score_to_level(self.overall)

    def summary_table(self) -> str:
        lines = ["Dimension                  Score  Level"]
        lines.append("-" * 42)
        dims = [
            ("Dependency Chain",     self.dependency),
            ("CVE & Version Risk",   self.risk),
            ("Banking Compliance",   self.compliance),
            ("Performance Impact",   self.performance),
            ("Change Advisory",      self.approval),
        ]
        for label, ag in dims:
            lines.append(f"{label:<26} {ag.score:>3}/100  [{ag.level}]")
        lines.append("=" * 42)
        lines.append(f"{'OVERALL':26} {self.overall:>3}/100  [{self.overall_level}]")
        return "\n".join(lines)


# ── Dependency Map ────────────────────────────────────────────────────────────

class BlastRadius(BaseModel):
    direct:   list[str]
    indirect: list[str]
    total:    int


class DependencyMap(BaseModel):
    metadata:                  dict
    depends_on:                dict[str, list[str]]
    depended_on_by:            dict[str, list[str]]
    blast_radius:              dict[str, BlastRadius]
    circular_dependencies:     list[list[str]]
    single_points_of_failure:  list[str]
    recommended_patch_order:   list[str]
    parallel_execution_groups: list[list[str]]


# ── Audit Trail ───────────────────────────────────────────────────────────────

class AuditEntry(BaseModel):
    timestamp:   str = Field(default_factory=lambda: datetime.now().isoformat())
    action:      str
    environment: EnvType
    operator:    str
    status:      AuditStatus
    risk_score:  Optional[int]  = None
    risk_level:  Optional[str]  = None
    notes:       str            = ""

    def to_log_line(self) -> str:
        lines = [
            f"[{self.timestamp}] ACTION={self.action} ENV={self.environment} USER={self.operator}",
            f"  STATUS={self.status}",
        ]
        if self.risk_score is not None:
            lines.append(f"  RISK_SCORE={self.risk_score}/100 [{self.risk_level}]")
        if self.notes:
            lines.append(f"  NOTES={self.notes}")
        lines.append("---")
        return "\n".join(lines)


# ── Approval Record ───────────────────────────────────────────────────────────

class ApprovalRecord(BaseModel):
    timestamp:   str = Field(default_factory=lambda: datetime.now().isoformat())
    environment: EnvType
    approver:    str
    level:       Literal["L1", "L2"]
    decision:    Literal["APPROVE", "ABORT"]
    reason:      str = ""
    risk_score:  int
    risk_level:  RiskLevel
