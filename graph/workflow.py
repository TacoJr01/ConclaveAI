"""
SAR Audit Workflow — LangGraph Graph Construction

Builds the StateGraph that orchestrates all 5 agents in sequence:

  START
    │
    ▼
  investigator_node
    │
    ▼
  compliance_node
    │
    ▼
  behavioral_node
    │
    ▼
  devil_advocate_node
    │
    ▼
  risk_arbiter_node
    │
    ▼
  END

The sequential design is intentional:
- Each agent sees prior findings (building context)
- Devil's Advocate gets ALL three prior reports to rebut
- Arbiter receives the complete picture

For parallel execution (faster but less context-aware), see the
commented-out parallel variant at the bottom of this file.
"""

from langgraph.graph import StateGraph, START, END

from schemas.state import SARState
from agents.investigator   import financial_investigator_node
from agents.compliance     import compliance_officer_node
from agents.behavioral     import behavioral_analyst_node
from agents.devil_advocate import devil_advocate_node
from agents.risk_arbiter   import risk_arbiter_node


def build_sar_audit_graph() -> StateGraph:
    """
    Constructs and compiles the SAR multi-agent audit graph.

    Returns a compiled LangGraph application ready to invoke.

    Usage:
        app = build_sar_audit_graph()
        result = app.invoke(initial_state(sar_text))
    """

    # Create the state graph
    graph = StateGraph(SARState)

    # ── Register all agent nodes ────────────────────────────────────────────
    graph.add_node("investigator",    financial_investigator_node)
    graph.add_node("compliance",      compliance_officer_node)
    graph.add_node("behavioral",      behavioral_analyst_node)
    graph.add_node("devil_advocate",  devil_advocate_node)
    graph.add_node("risk_arbiter",    risk_arbiter_node)

    # ── Wire the sequential flow ────────────────────────────────────────────
    graph.add_edge(START,            "investigator")
    graph.add_edge("investigator",   "compliance")
    graph.add_edge("compliance",     "behavioral")
    graph.add_edge("behavioral",     "devil_advocate")
    graph.add_edge("devil_advocate", "risk_arbiter")
    graph.add_edge("risk_arbiter",   END)

    # Compile and return
    return graph.compile()


# ── Optional: Parallel Variant ─────────────────────────────────────────────────
# Use this if you want faster execution and don't need agents to see each other's
# findings (investigator, compliance, behavioral run simultaneously).
#
# def build_parallel_sar_graph() -> StateGraph:
#     graph = StateGraph(SARState)
#
#     graph.add_node("investigator",   financial_investigator_node)
#     graph.add_node("compliance",     compliance_officer_node)
#     graph.add_node("behavioral",     behavioral_analyst_node)
#     graph.add_node("devil_advocate", devil_advocate_node)
#     graph.add_node("risk_arbiter",   risk_arbiter_node)
#
#     # Fan out: all three analysis agents run in parallel from START
#     graph.add_edge(START, "investigator")
#     graph.add_edge(START, "compliance")
#     graph.add_edge(START, "behavioral")
#
#     # Fan in: Devil's Advocate waits for all three
#     graph.add_edge("investigator",   "devil_advocate")
#     graph.add_edge("compliance",     "devil_advocate")
#     graph.add_edge("behavioral",     "devil_advocate")
#
#     graph.add_edge("devil_advocate", "risk_arbiter")
#     graph.add_edge("risk_arbiter",   END)
#
#     return graph.compile()
