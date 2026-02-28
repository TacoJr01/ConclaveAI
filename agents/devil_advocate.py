"""
Agent 4: Devil's Advocate

Challenges all prior findings and argues for innocent explanations:
- Rebuts each red flag with legitimate business context
- Identifies investigator bias and false positive risks
- Provides the strongest possible innocent narrative
- Reduces false positives — critical for audit quality
"""

from langchain_core.messages import AIMessage
from schemas.state import SARState
from utils.llm import get_llm
from utils.prompts import build_devil_advocate_prompt


def devil_advocate_node(state: SARState) -> SARState:
    """
    LangGraph node — Devil's Advocate.

    Reads:  ALL prior agent findings
    Writes: state["devil_advocate_findings"]
    """
    print("\n⚖️  Devil's Advocate challenging findings...")

    llm = get_llm("devil_advocate")
    prompt = build_devil_advocate_prompt()
    chain = prompt | llm

    investigator_findings = state.get("investigator_findings") or "No findings."
    compliance_findings   = state.get("compliance_findings")   or "No findings."
    behavioral_findings   = state.get("behavioral_findings")   or "No findings."

    try:
        response: AIMessage = chain.invoke({
            "sar_text":              state["sar_text"],
            "investigator_findings": investigator_findings,
            "compliance_findings":   compliance_findings,
            "behavioral_findings":   behavioral_findings,
        })

        findings = response.content
        print(f"   ✓ Devil's Advocate complete ({len(findings)} chars)")

        return {**state, "devil_advocate_findings": findings}

    except Exception as e:
        error_msg = f"Devil's Advocate agent error: {str(e)}"
        print(f"   ✗ {error_msg}")
        errors = state.get("errors", []) or []
        return {
            **state,
            "devil_advocate_findings": "AGENT ERROR — Could not complete analysis.",
            "errors": errors + [error_msg]
        }
