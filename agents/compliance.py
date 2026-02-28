"""
Agent 2: Compliance Officer

Reviews the SAR for regulatory and policy compliance failures:
- CTR / SAR filing obligations
- BSA / FATF / FinCEN violations
- KYC/CDD/EDD gaps
- Internal escalation failures
- Sanction screening gaps
"""

from langchain_core.messages import AIMessage
from schemas.state import SARState
from utils.llm import get_llm
from utils.prompts import build_compliance_prompt


def compliance_officer_node(state: SARState) -> SARState:
    """
    LangGraph node — Compliance Officer.

    Reads:  state["sar_text"], state["investigator_findings"]
    Writes: state["compliance_findings"]
    """
    print("\n📋 Compliance Officer reviewing...")

    llm = get_llm("compliance")
    prompt = build_compliance_prompt()
    chain = prompt | llm

    # Provide fallback if investigator had an error
    investigator_findings = state.get("investigator_findings") or "No prior findings available."

    try:
        response: AIMessage = chain.invoke({
            "sar_text": state["sar_text"],
            "investigator_findings": investigator_findings,
        })

        findings = response.content
        print(f"   ✓ Compliance review complete ({len(findings)} chars)")

        return {**state, "compliance_findings": findings}

    except Exception as e:
        error_msg = f"Compliance agent error: {str(e)}"
        print(f"   ✗ {error_msg}")
        errors = state.get("errors", []) or []
        return {
            **state,
            "compliance_findings": "AGENT ERROR — Could not complete analysis.",
            "errors": errors + [error_msg]
        }
