# run_agent.py
import os
import sys
import logging
from src.agent.agent import SREAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set.")
        sys.exit(1)

    agent = SREAgent(model_name="gpt-4o-mini")

    # Accept user prompt from CLI argument or default to a dynamic alert query
    query = " ".join(sys.argv[1:]) if len(
        sys.argv) > 1 else "Alert: payment-service is throwing 500 errors. Find the root cause and who merged the breaking change."

    print("\n=================================================")
    print("      AUTONOMOUS SRE AGENT INVESTIGATION          ")
    print("=================================================")
    print(f"Query: {query}\n")

    rca_report = agent.investigate(query)

    print("\n=================================================")
    print("            ROOT CAUSE ANALYSIS REPORT            ")
    print("=================================================")
    print(rca_report)
    print("=================================================\n")