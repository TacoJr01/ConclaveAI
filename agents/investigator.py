"""
Agent 1: Financial Investigator

Analyzes the SAR for financial red flags:
- Transaction structuring / smurfing
- Layering patterns
- Velocity anomalies
- Geographic / counterparty risk
- Source of funds inconsistencies
"""

from langchain_core.messages import AIMessage
from schemas.state import SARState
from utils.llm import get_llm
from utils.prompts import build_investigator_prompt


def financial_investigator_node(state: SARState) -> SARState:
    """
    LangGraph node — Financial Investigator.
    
    Reads: state["sar_text"]
    Writes: state["investigator_findings"]
    """
    print("\n🔍 Financial Investigator analyzing...")

    llm = get_llm("investigator")
    prompt = build_investigator_prompt()
    chain = prompt | llm

    try:
        response: AIMessage = chain.invoke({
            "sar_text": state["sar_text"]
        })

        findings = response.content
        print(f"   ✓ Investigator complete ({len(findings)} chars)")

        return {**state, "investigator_findings": findings}

    except Exception as e:
        error_msg = f"Investigator agent error: {str(e)}"
        print(f"   ✗ {error_msg}")
        errors = state.get("errors", []) or []
        return {
            **state,
            "investigator_findings": "AGENT ERROR — Could not complete analysis.",
            "errors": errors + [error_msg]
        }
