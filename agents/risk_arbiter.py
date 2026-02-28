"""
Agent 5: Risk Arbiter

The final synthesizer — reads ALL agent findings and produces the verdict:
- Weighs suspicion vs. exculpatory evidence
- Produces a calibrated Risk Score (0–100)
- Determines Confidence Level
- Issues a clear Escalation Recommendation
- Writes audit-quality Final Summary
"""

import re
from langchain_core.messages import AIMessage
from schemas.state import SARState
from utils.llm import get_arbiter_llm
from utils.prompts import build_arbiter_prompt


def risk_arbiter_node(state: SARState) -> SARState:
    """
    LangGraph node — Risk Arbiter (Final Synthesizer).

    Reads:  ALL prior agent findings
    Writes: risk_score, confidence_level, suspicion_level, 
            counter_explanation, recommendation, final_summary
    """
    print("\n🎯 Risk Arbiter synthesizing final verdict...")

    llm = get_arbiter_llm()
    prompt = build_arbiter_prompt()
    chain = prompt | llm

    investigator_findings  = state.get("investigator_findings")  or "No findings."
    compliance_findings    = state.get("compliance_findings")    or "No findings."
    behavioral_findings    = state.get("behavioral_findings")    or "No findings."
    devil_advocate_findings = state.get("devil_advocate_findings") or "No findings."

    try:
        response: AIMessage = chain.invoke({
            "sar_text":               state["sar_text"],
            "investigator_findings":  investigator_findings,
            "compliance_findings":    compliance_findings,
            "behavioral_findings":    behavioral_findings,
            "devil_advocate_findings": devil_advocate_findings,
        })

        raw_output = response.content
        print(f"   ✓ Risk Arbiter verdict complete ({len(raw_output)} chars)")

        # Parse structured fields from the arbiter's output
        parsed = _parse_arbiter_output(raw_output)

        return {
            **state,
            "final_summary":      raw_output,          # Full text preserved
            "risk_score":         parsed["risk_score"],
            "confidence_level":   parsed["confidence_level"],
            "suspicion_level":    parsed["suspicion_level"],
            "counter_explanation": parsed["counter_explanation"],
            "recommendation":     parsed["recommendation"],
        }

    except Exception as e:
        error_msg = f"Risk Arbiter error: {str(e)}"
        print(f"   ✗ {error_msg}")
        errors = state.get("errors", []) or []
        return {
            **state,
            "final_summary": "AGENT ERROR — Could not complete risk synthesis.",
            "risk_score": None,
            "confidence_level": None,
            "suspicion_level": "UNKNOWN",
            "counter_explanation": "Unable to assess.",
            "recommendation": "MANUAL REVIEW REQUIRED",
            "errors": errors + [error_msg]
        }


def _parse_arbiter_output(text: str) -> dict:
    """
    Extract structured fields from the Risk Arbiter's free-text output.
    Uses regex with sensible fallbacks if parsing fails.
    """
    result = {
        "risk_score":         50,       # Default: Moderate
        "confidence_level":   50,       # Default: 50%
        "suspicion_level":    "MODERATE",
        "counter_explanation": "",
        "recommendation":     "ESCALATE",
    }

    # Risk Score — look for "RISK SCORE: 75" or "Risk Score: 75/100"
    risk_match = re.search(
        r'RISK SCORE[:\s]+(\d{1,3})(?:/100)?',
        text, re.IGNORECASE
    )
    if risk_match:
        score = int(risk_match.group(1))
        result["risk_score"] = max(0, min(100, score))  # Clamp to 0-100

    # Confidence Level — look for "CONFIDENCE LEVEL: 71%" or "Confidence: 71"
    conf_match = re.search(
        r'CONFIDENCE(?:\s+LEVEL)?[:\s]+(\d{1,3})%?',
        text, re.IGNORECASE
    )
    if conf_match:
        conf = int(conf_match.group(1))
        result["confidence_level"] = max(0, min(100, conf))

    # Suspicion Level — look for the keyword
    susp_match = re.search(
        r'SUSPICION LEVEL[:\s]+(MINIMAL|LOW|MODERATE|HIGH|CRITICAL)',
        text, re.IGNORECASE
    )
    if susp_match:
        result["suspicion_level"] = susp_match.group(1).upper()
    else:
        # Infer from risk score
        score = result["risk_score"]
        if score <= 20:   result["suspicion_level"] = "MINIMAL"
        elif score <= 40: result["suspicion_level"] = "LOW"
        elif score <= 60: result["suspicion_level"] = "MODERATE"
        elif score <= 80: result["suspicion_level"] = "HIGH"
        else:             result["suspicion_level"] = "CRITICAL"

    # Recommendation
    rec_match = re.search(
        r'RECOMMENDATION[:\s]+(DISMISS|MONITOR|ESCALATE|URGENT)',
        text, re.IGNORECASE
    )
    if rec_match:
        result["recommendation"] = rec_match.group(1).upper()

    # Counter Explanation — extract the line after "BEST COUNTER EXPLANATION:"
    counter_match = re.search(
        r'BEST COUNTER EXPLANATION[:\s]+(.+?)(?:\n[A-Z]|\Z)',
        text, re.IGNORECASE | re.DOTALL
    )
    if counter_match:
        result["counter_explanation"] = counter_match.group(1).strip()[:500]  # Cap at 500 chars

    return result
