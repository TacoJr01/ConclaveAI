"""
Report Formatter — Produces readable audit committee output

Uses `rich` for terminal formatting. Falls back to plain text if unavailable.
"""

from schemas.state import SARState

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.rule import Rule
    from rich.columns import Columns
    from rich import print as rprint
    RICH_AVAILABLE = True
    console = Console()
except ImportError:
    RICH_AVAILABLE = False
    console = None


SUSPICION_COLORS = {
    "MINIMAL":  "bright_green",
    "LOW":      "green",
    "MODERATE": "yellow",
    "HIGH":     "red",
    "CRITICAL": "bright_red",
    "UNKNOWN":  "grey50",
}

RECOMMENDATION_ICONS = {
    "DISMISS":                 "✅",
    "MONITOR":                 "👁️ ",
    "ESCALATE":                "⚠️ ",
    "URGENT":                  "🚨",
    "MANUAL REVIEW REQUIRED":  "🔧",
}


def format_report(state: SARState) -> str:
    """
    Generate the full audit report from final state.
    Returns formatted string; also prints to terminal with rich if available.
    """
    if RICH_AVAILABLE:
        return _rich_report(state)
    else:
        return _plain_report(state)


def _rich_report(state: SARState) -> str:
    """Rich-formatted terminal report."""

    console.print()
    console.rule("[bold white]SAR MULTI-AGENT AUDIT REPORT[/bold white]", style="white")
    console.print()

    # ── Section helper ──────────────────────────────────────────────────────
    def section(icon: str, title: str, content: str, border_style: str = "dim white"):
        console.print(Panel(
            content.strip(),
            title=f"{icon}  {title}",
            border_style=border_style,
            padding=(0, 2),
        ))
        console.print()

    # ── Individual agent sections ────────────────────────────────────────────
    section("🔍", "FINANCIAL INVESTIGATOR",
            state.get("investigator_findings") or "No findings.",
            "blue")

    section("📋", "COMPLIANCE OFFICER",
            state.get("compliance_findings") or "No findings.",
            "cyan")

    section("🧠", "BEHAVIORAL ANALYST",
            state.get("behavioral_findings") or "No findings.",
            "magenta")

    section("⚖️ ", "DEVIL'S ADVOCATE",
            state.get("devil_advocate_findings") or "No findings.",
            "yellow")

    # ── Final Verdict ────────────────────────────────────────────────────────
    suspicion = state.get("suspicion_level", "UNKNOWN")
    risk_score = state.get("risk_score")
    confidence = state.get("confidence_level")
    recommendation = state.get("recommendation", "MANUAL REVIEW REQUIRED")
    counter = state.get("counter_explanation", "N/A")

    susp_color = SUSPICION_COLORS.get(suspicion, "white")
    rec_icon   = RECOMMENDATION_ICONS.get(recommendation, "📌")

    score_bar = _score_bar(risk_score) if risk_score is not None else "N/A"

    verdict_text = (
        f"[bold]Suspicion Level:[/bold]   [{susp_color}]{suspicion}[/{susp_color}]\n"
        f"[bold]Risk Score:[/bold]        [{susp_color}]{risk_score}/100[/{susp_color}]  {score_bar}\n"
        f"[bold]Confidence:[/bold]        {confidence}%\n"
        f"[bold]Counter Explanation:[/bold] {counter}\n"
        f"[bold]Recommendation:[/bold]    {rec_icon}  [bold {susp_color}]{recommendation}[/bold {susp_color}]"
    )

    console.print(Panel(
        verdict_text,
        title="🎯  RISK ARBITER — FINAL VERDICT",
        border_style=susp_color,
        padding=(1, 2),
    ))

    # ── Errors ───────────────────────────────────────────────────────────────
    errors = state.get("errors", [])
    if errors:
        console.print()
        console.print(Panel(
            "\n".join(f"• {e}" for e in errors),
            title="⚠️  Agent Errors",
            border_style="red",
        ))

    console.rule(style="white")
    console.print()

    return _plain_report(state)  # Also return plain text for logging


def _plain_report(state: SARState) -> str:
    """Plain text report for logging / file export."""

    sep = "═" * 64
    lines = [
        sep,
        "         SAR MULTI-AGENT AUDIT REPORT",
        sep,
        "",
        "🔍 FINANCIAL INVESTIGATOR",
        "─" * 40,
        (state.get("investigator_findings") or "No findings."),
        "",
        "📋 COMPLIANCE OFFICER",
        "─" * 40,
        (state.get("compliance_findings") or "No findings."),
        "",
        "🧠 BEHAVIORAL ANALYST",
        "─" * 40,
        (state.get("behavioral_findings") or "No findings."),
        "",
        "⚖️  DEVIL'S ADVOCATE",
        "─" * 40,
        (state.get("devil_advocate_findings") or "No findings."),
        "",
        "🎯 RISK ARBITER — FINAL VERDICT",
        "─" * 40,
        f"Suspicion Level:      {state.get('suspicion_level', 'UNKNOWN')}",
        f"Risk Score:           {state.get('risk_score', 'N/A')}/100",
        f"Confidence Level:     {state.get('confidence_level', 'N/A')}%",
        f"Counter Explanation:  {state.get('counter_explanation', 'N/A')}",
        f"Recommendation:       {state.get('recommendation', 'N/A')}",
        "",
    ]

    errors = state.get("errors", [])
    if errors:
        lines += ["⚠️  ERRORS:", *[f"  • {e}" for e in errors], ""]

    lines.append(sep)
    return "\n".join(lines)


def _score_bar(score: int, width: int = 20) -> str:
    """Visual progress bar for the risk score."""
    filled = int((score / 100) * width)
    empty  = width - filled
    return f"[{'█' * filled}{'░' * empty}]"


def save_report(state: SARState, path: str = "sar_audit_report.txt") -> None:
    """Save the plain text report to a file."""
    report = _plain_report(state)
    with open(path, "w") as f:
        f.write(report)
    print(f"📄 Report saved to: {path}")
