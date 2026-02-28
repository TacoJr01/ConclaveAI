"""
SAR Multi-Agent Audit System — Main Entry Point

Usage:
    # Interactive mode (paste SAR text):
    python main.py

    # File mode (load SAR from file):
    python main.py --file my_sar.txt

    # Quick mode (use built-in sample SAR):
    python main.py --sample

    # Save report to file:
    python main.py --sample --output report.txt
"""

import argparse
import sys
import time

from schemas.state import initial_state
from graph.workflow import build_sar_audit_graph
from utils.llm import check_ollama_connection
from utils.reporter import format_report, save_report


# ── Sample SARs for testing ────────────────────────────────────────────────────

SAMPLE_SAR_1 = """
SUBJECT: John Doe | Account: #CHK-78234 | Period: Jan 1 – Feb 28, 2024

NARRATIVE:
Customer John Doe, a previously low-activity account holder (average monthly 
volume $3,200), began conducting high-frequency cash deposits starting January 3rd.
Over 30 days, 47 separate cash deposits were made totaling $428,500. 
Each deposit was between $8,400 and $9,800 — consistently just below the $10,000 
Currency Transaction Report threshold.

Customer stated income source as "freelance consulting." Prior employment records 
on file (2022 account opening) show retail management employment at approximately 
$47,000 annual salary. No updated KYC documentation has been collected since 2022.

Immediately following deposit activity, three outgoing international wire transfers 
were initiated: $142,000 to Meridian Holdings LLC (Cayman Islands), $139,500 to 
Pacific Rim Trading Co. (British Virgin Islands), $131,000 to Orion Asset Partners 
(Panama). All three entities appear in 2021 FinCEN shell company advisories.

Wire approvals were processed by a single operations officer (Badge: OPS-1142) 
without secondary approval, in apparent violation of the institution's dual-control 
policy for international wires exceeding $50,000. No EDD review was triggered.

Customer visited branch twice during this period. Branch manager noted customer 
seemed "unusually nervous" and asked whether transactions were being reported 
to authorities.
"""

SAMPLE_SAR_2 = """
SUBJECT: Sunrise Restaurant Group LLC | Account: #BUS-44219 | Period: Q4 2023

NARRATIVE:
Sunrise Restaurant Group LLC (SIC: 5812, full-service restaurants) has operated 
a business checking account since 2018 with average monthly deposits of $180,000, 
consistent with a reported 12-location restaurant chain.

In Q4 2023, monthly deposits increased to $890,000 per month — a 394% increase — 
with no corresponding change in business filings, payroll increases, or new location 
openings per public records. The business cited "catering expansion" but no new 
catering contracts were produced upon informal request.

Cash deposits account for 94% of all deposits (historical: 67%). Unusually, 
deposits are made at 23 different branch locations across 4 states, rather than 
the company's usual 3 local branches.

Outgoing ACH payments of $245,000 per month began flowing to Crestwood Provisions 
LLC — a newly registered food distributor (registered Oct 2023, 2 weeks before 
first payment). Crestwood shares a registered agent with two entities previously 
flagged in a 2022 state AG investigation into wage theft.

The company's CPA firm requested copies of statements "for tax restructuring" 
in December 2023. No prior tax-related account access requests on file.
"""


def get_sar_input(args) -> str:
    """Get SAR text from args, file, or interactive input."""

    if args.sample == 1:
        print("📋 Using Sample SAR #1 (Individual structuring case)")
        return SAMPLE_SAR_1

    if args.sample == 2:
        print("📋 Using Sample SAR #2 (Business layering case)")
        return SAMPLE_SAR_2

    if args.file:
        with open(args.file, "r") as f:
            sar_text = f.read()
        print(f"📄 Loaded SAR from: {args.file}")
        return sar_text

    # Interactive mode
    print("\n" + "═" * 60)
    print("  SAR MULTI-AGENT AUDIT SYSTEM")
    print("  Paste your SAR narrative below.")
    print("  When done, enter a blank line followed by END")
    print("═" * 60 + "\n")

    lines = []
    print("SAR Text (end with 'END' on its own line):")
    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        lines.append(line)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="SAR Multi-Agent Audit System — LangGraph + Ollama"
    )
    parser.add_argument(
        "--sample",
        type=int,
        choices=[1, 2],
        help="Use built-in sample SAR (1 or 2) for testing"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Path to SAR text file"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Save report to this file path"
    )
    parser.add_argument(
        "--skip-health-check",
        action="store_true",
        help="Skip Ollama connection check (for faster startup)"
    )
    args = parser.parse_args()

    # ── Health check ─────────────────────────────────────────────────────────
    if not args.skip_health_check:
        print("\n🔌 Checking Ollama connection...")
        if not check_ollama_connection():
            print("\n❌ Ollama is not available. Please:")
            print("   1. Install Ollama: https://ollama.ai")
            print("   2. Run: ollama pull llama3.1")
            print("   3. Run: ollama serve")
            sys.exit(1)

    # ── Get SAR input ─────────────────────────────────────────────────────────
    sar_text = get_sar_input(args)

    if not sar_text.strip():
        print("❌ No SAR text provided. Exiting.")
        sys.exit(1)

    print(f"\n📝 SAR length: {len(sar_text)} characters")

    # ── Build graph ───────────────────────────────────────────────────────────
    print("\n🔨 Building agent graph...")
    app = build_sar_audit_graph()

    # ── Run the audit ─────────────────────────────────────────────────────────
    print("\n🚀 Starting multi-agent SAR audit...")
    print("   This will take 1-3 minutes depending on your model.\n")

    start_time = time.time()
    state = initial_state(sar_text)

    try:
        final_state = app.invoke(state)
    except Exception as e:
        print(f"\n❌ Fatal error during agent execution: {e}")
        print("   Check that Ollama is running and your model is available.")
        raise

    elapsed = time.time() - start_time
    print(f"\n⏱️  Completed in {elapsed:.1f} seconds")

    # ── Format and display report ─────────────────────────────────────────────
    report = format_report(final_state)

    # ── Save if requested ─────────────────────────────────────────────────────
    if args.output:
        save_report(final_state, args.output)


if __name__ == "__main__":
    main()
