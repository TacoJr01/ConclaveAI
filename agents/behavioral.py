"""
Agent 3: Behavioral Analyst

Examines the human/behavioral elements of the SAR:
- Intent masking signals
- Narrative inconsistencies
- Justification plausibility
- Lifestyle vs. income mismatches
- Linguistic/psychological indicators
"""

from langchain_core.messages import AIMessage
from schemas.state import SARState
from utils.llm import get_llm
from utils.prompts import build_behavioral_prompt


def behavioral_analyst_node(state: SARState) -> SARState:
    """
    LangGraph node — Behavioral Analyst.

    Reads:  state["sar_text"], state["investigator_findings"], state["compliance_findings"]
    Writes: state["behavioral_findings"]
    """
    print("\n🧠 Behavioral Analyst examining...")

    llm = get_llm("behavioral")
    prompt = build_behavioral_prompt()
    chain = prompt | llm

    investigator_findings = state.get("investigator_findings") or "No prior findings available."
    compliance_findings   = state.get("compliance_findings")   or "No prior findings available."

    try:
        response: AIMessage = chain.invoke({
            "sar_text":               state["sar_text"],
            "investigator_findings":  investigator_findings,
            "compliance_findings":    compliance_findings,
        })

        findings = response.content
        print(f"   ✓ Behavioral analysis complete ({len(findings)} chars)")

        return {**state, "behavioral_findings": findings}

    except Exception as e:
        error_msg = f"Behavioral agent error: {str(e)}"
        print(f"   ✗ {error_msg}")
        errors = state.get("errors", []) or []
        return {
            **state,
            "behavioral_findings": "AGENT ERROR — Could not complete analysis.",
            "errors": errors + [error_msg]
        }
