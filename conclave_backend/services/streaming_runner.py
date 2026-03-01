"""
Streaming Agent Runner

Runs each LangGraph agent sequentially and yields Server-Sent Events (SSE)
after each agent completes. This gives the frontend real-time updates:

  → investigator_done  (frontend updates INV-1 to consensus)
  → compliance_done    (frontend updates COMP-2 to consensus)
  → behavioral_done    (frontend updates BEH-3 to consensus)
  → devil_done         (frontend updates ADV-4 to debating)
  → arbiter_done       (frontend shows final verdict)
  → complete           (all done, full state sent)

Each event is JSON. The frontend listens via EventSource or fetch+ReadableStream.
"""

import json
import sys
import os
from typing import Generator

# Add parent directory to path so we can import the agent modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))


def run_agents_streaming(sar_text: str) -> Generator[str, None, None]:
    """
    Generator that runs all 5 agents and yields SSE-formatted strings.
    
    Usage in FastAPI:
        return StreamingResponse(run_agents_streaming(text), media_type="text/event-stream")
    
    Each yielded string is:
        "data: {json}\\n\\n"
    """

    def event(name: str, payload: dict) -> str:
        return f"data: {json.dumps({'event': name, **payload})}\n\n"

    yield event("status", {"message": "Committee convened", "agent": None})

    # Import agents (these live in the sar_audit_system folder)
    try:
        from agents.investigator   import financial_investigator_node
        from agents.compliance     import compliance_officer_node
        from agents.behavioral     import behavioral_analyst_node
        from agents.devil_advocate import devil_advocate_node
        from agents.risk_arbiter   import risk_arbiter_node
        from schemas.state         import initial_state
    except ImportError as e:
        yield event("error", {"message": f"Could not import agents: {e}. Make sure sar_audit_system is in your Python path."})
        return

    # ── Build initial state ────────────────────────────────────────────────────
    state = initial_state(sar_text)

    # ── Agent 1: Financial Investigator ───────────────────────────────────────
    yield event("agent_start", {"agent": "INV-1", "agent_key": "INV1", "message": "Analyzing transaction patterns..."})
    try:
        state = financial_investigator_node(state)
        yield event("agent_done", {
            "agent":     "INV-1",
            "agent_key": "INV1",
            "findings":  state.get("investigator_findings", ""),
            "status":    "consensus",
        })
    except Exception as e:
        yield event("agent_error", {"agent": "INV-1", "error": str(e)})

    # ── Agent 2: Compliance Officer ───────────────────────────────────────────
    yield event("agent_start", {"agent": "COMP-2", "agent_key": "COMP2", "message": "Checking regulatory compliance..."})
    try:
        state = compliance_officer_node(state)
        yield event("agent_done", {
            "agent":     "COMP-2",
            "agent_key": "COMP2",
            "findings":  state.get("compliance_findings", ""),
            "status":    "consensus",
        })
    except Exception as e:
        yield event("agent_error", {"agent": "COMP-2", "error": str(e)})

    # ── Agent 3: Behavioral Analyst ───────────────────────────────────────────
    yield event("agent_start", {"agent": "BEH-3", "agent_key": "BEH3", "message": "Analyzing behavioral patterns..."})
    try:
        state = behavioral_analyst_node(state)
        yield event("agent_done", {
            "agent":     "BEH-3",
            "agent_key": "BEH3",
            "findings":  state.get("behavioral_findings", ""),
            "status":    "consensus",
        })
    except Exception as e:
        yield event("agent_error", {"agent": "BEH-3", "error": str(e)})

    # ── Agent 4: Devil's Advocate ─────────────────────────────────────────────
    yield event("agent_start", {"agent": "ADV-4", "agent_key": "ADV4", "message": "Building counter-arguments..."})
    try:
        state = devil_advocate_node(state)
        yield event("agent_done", {
            "agent":     "ADV-4",
            "agent_key": "ADV4",
            "findings":  state.get("devil_advocate_findings", ""),
            "status":    "debating",
        })
    except Exception as e:
        yield event("agent_error", {"agent": "ADV-4", "error": str(e)})

    # ── Agent 5: Risk Arbiter ─────────────────────────────────────────────────
    yield event("agent_start", {"agent": "ARB-5", "agent_key": "ARB5", "message": "Synthesizing final verdict..."})
    try:
        state = risk_arbiter_node(state)
        yield event("agent_done", {
            "agent":     "ARB-5",
            "agent_key": "ARB5",
            "findings":  state.get("final_summary", ""),
            "status":    "escalated" if (state.get("risk_score") or 0) > 70 else "consensus",
        })
    except Exception as e:
        yield event("agent_error", {"agent": "ARB-5", "error": str(e)})

    # ── Final complete event ───────────────────────────────────────────────────
    yield event("complete", {
        "investigator_findings":  state.get("investigator_findings", ""),
        "compliance_findings":    state.get("compliance_findings", ""),
        "behavioral_findings":    state.get("behavioral_findings", ""),
        "devil_advocate_findings": state.get("devil_advocate_findings", ""),
        "final_summary":          state.get("final_summary", ""),
        "risk_score":             state.get("risk_score"),
        "confidence_level":       state.get("confidence_level"),
        "suspicion_level":        state.get("suspicion_level", "UNKNOWN"),
        "recommendation":         state.get("recommendation", "MANUAL REVIEW REQUIRED"),
        "counter_explanation":    state.get("counter_explanation", ""),
        "errors":                 state.get("errors", []),
    })