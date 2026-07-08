"""
main.py
Simple CLI interface for the Internal Operations AI Agent.

Usage:
    python main.py
    (then type your request, or 'exit' to quit)

    or single-shot:
    python main.py "How do I reset my password?"
"""

import sys
import json
from agent import run_agent


def main():
    if len(sys.argv) > 1:
        user_input = " ".join(sys.argv[1:])
        output = run_agent(user_input)
        print(json.dumps(output, indent=2))
        return

    print("=== Internal Operations AI Agent ===")
    print("Type your request below. Type 'exit' to quit.\n")

    while True:
        user_input = input("Input:\n> ").strip()
        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if not user_input:
            continue

        output = run_agent(user_input)
        print("\nOutput:")
        print(json.dumps(output, indent=2))
        print()


if __name__ == "__main__":
    main()
