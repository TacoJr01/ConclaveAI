# SAR Multi-Agent Audit System (LangGraph + Ollama)

A production-grade multi-agent system for SAR (Suspicious Activity Report) analysis using LangGraph orchestration and local LLMs via Ollama.

## Architecture

```
SAR Input
    │
    ▼
┌─────────────────────────────────────────────┐
│              LangGraph State Machine         │
│                                             │
│  Agent 1: Financial Investigator            │
│      ↓                                      │
│  Agent 2: Compliance Officer                │
│      ↓                                      │
│  Agent 3: Behavioral Analyst                │
│      ↓                                      │
│  Agent 4: Devil's Advocate                  │
│      ↓                                      │
│  Agent 5: Risk Arbiter (Final Synthesis)    │
└─────────────────────────────────────────────┘
    │
    ▼
Final Report: Risk Score + Confidence + Recommendation
```

## Setup

### 1. Install Dependencies
```bash
pip install langgraph langchain langchain-community langchain-ollama pydantic rich
```

### 2. Install & Start Ollama
```bash
# macOS / Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model (choose one):
ollama pull llama3.1        # Best for reasoning
ollama pull mixtral         # Great for multi-role
ollama pull mistral         # Lighter option
ollama pull llama3.2        # Fast, good quality

# Start Ollama server
ollama serve
```

### 3. Run the System
```bash
python main.py
```

## Project Structure
```
sar_audit_system/
├── main.py                    # Entry point & CLI
├── schemas/
│   └── state.py               # Shared LangGraph state schema
├── agents/
│   ├── investigator.py        # Agent 1: Financial Investigator
│   ├── compliance.py          # Agent 2: Compliance Officer
│   ├── behavioral.py          # Agent 3: Behavioral Analyst
│   ├── devil_advocate.py      # Agent 4: Devil's Advocate
│   └── risk_arbiter.py        # Agent 5: Risk Arbiter
├── graph/
│   └── workflow.py            # LangGraph graph construction
└── utils/
    ├── llm.py                 # Ollama LLM setup
    ├── prompts.py             # All agent prompt templates
    └── reporter.py            # Final report formatting
```

## Configuration

Edit `utils/llm.py` to change model:
```python
MODEL_NAME = "llama3.1"  # or "mixtral", "mistral", etc.
```

## Example SAR Input

The system accepts free-text SAR narratives like:
```
Customer John Doe, account #12345, conducted 47 cash deposits 
over 30 days, each just under $10,000. Total: $420,000. 
Customer claims income from "consulting" but prior records 
show retail employment at $45k/year. Wire transfers to 
3 shell companies in Cayman Islands followed.
```

## Output Format
```
════════════════════════════════════════════════
         SAR MULTI-AGENT AUDIT REPORT
════════════════════════════════════════════════

🔍 FINANCIAL INVESTIGATOR
   • Transaction structuring (47 deposits below CTR threshold)
   • Velocity anomaly: 1.57 transactions/day
   • Cross-border layering to offshore entities

📋 COMPLIANCE OFFICER
   • CTR filing likely triggered — verify filing status
   • Policy breach: No enhanced due diligence documented
   • FATF Recommendation 20 applies

🧠 BEHAVIORAL ANALYST
   • Income narrative inconsistent with transaction volume
   • "Consulting" explanation implausible at stated income level
   • Evasive framing in original SAR narrative

⚖️  DEVIL'S ADVOCATE
   • Cash-intensive business sectors can show this pattern
   • Cayman entities exist legitimately for tax purposes
   • No direct evidence of criminal proceeds

🎯 RISK ARBITER — FINAL VERDICT
   ⚠️  Suspicion Level:   HIGH
   🔢 Risk Score:         78/100
   📊 Confidence:         71%
   📌 Recommendation:     ESCALATE — File STR, flag for investigation
════════════════════════════════════════════════
```
