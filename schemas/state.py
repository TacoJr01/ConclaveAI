"""
SAR Audit System — Shared LangGraph State Schema

This TypedDict is passed between all agents in the graph.
Each agent reads previous findings and adds its own.
"""

from typing import TypedDict, Optional, List
from dataclasses import dataclass, field


class SARState(TypedDict):
    """
    The shared state that flows through the entire agent graph.
    
    Each agent reads what it needs and writes only its own field.
    The Risk Arbiter reads ALL fields to produce the final verdict.
    """

    # ── Input ──────────────────────────────────────────────────────────────
    sar_text: str                          # Raw SAR narrative / audit trail

    # ── Agent Outputs (populated sequentially) ────────────────────────────
    investigator_findings: Optional[str]   # Financial Investigator output
    compliance_findings: Optional[str]     # Compliance Officer output
    behavioral_findings: Optional[str]     # Behavioral Analyst output
    devil_advocate_findings: Optional[str] # Devil's Advocate output

    # ── Final Verdict (from Risk Arbiter) ─────────────────────────────────
    risk_score: Optional[int]              # 0–100
    confidence_level: Optional[int]        # 0–100 (%)
    suspicion_level: Optional[str]         # LOW / MODERATE / HIGH / CRITICAL
    counter_explanation: Optional[str]     # Best legitimate explanation
    recommendation: Optional[str]          # DISMISS / MONITOR / ESCALATE / URGENT
    final_summary: Optional[str]           # Full narrative summary

    # ── Metadata ───────────────────────────────────────────────────────────
    errors: Optional[List[str]]            # Any agent errors encountered


@dataclass
class AgentFinding:
    """Structured finding from an individual agent."""
    agent_name: str
    role: str
    findings: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    raw_output: str = ""

    def to_string(self) -> str:
        lines = [f"[{self.agent_name} — {self.role}]"]
        if self.findings:
            lines.append("Findings:")
            for f in self.findings:
                lines.append(f"  • {f}")
        if self.flags:
            lines.append("Flags Raised:")
            for flag in self.flags:
                lines.append(f"  ⚑ {flag}")
        return "\n".join(lines)


def initial_state(sar_text: str) -> SARState:
    """Create a fresh state with only the SAR input populated."""
    return SARState(
        sar_text=sar_text,
        investigator_findings=None,
        compliance_findings=None,
        behavioral_findings=None,
        devil_advocate_findings=None,
        risk_score=None,
        confidence_level=None,
        suspicion_level=None,
        counter_explanation=None,
        recommendation=None,
        final_summary=None,
        errors=[],
    )
