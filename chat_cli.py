"""Interactive CLI chat for the matching agent."""
from __future__ import annotations

import argparse

from matching_agent import MatchingAgent

BANNER = "Agentic Profile Matching - type a query, /trace to see reasoning, /reset to restart, /quit to exit."


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--resumes", help="Resume directory (default: data/resumes)")
    ap.add_argument("--trace", action="store_true", help="Print the agent reasoning trace after each reply")
    args = ap.parse_args()

    agent = MatchingAgent(args.resumes)
    print(BANNER)
    while True:
        try:
            message = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message:
            continue
        if message in ("/quit", "/exit"):
            break
        if message == "/reset":
            agent.reset()
            print("Conversation reset.")
            continue
        if message == "/trace":
            print("\n".join(f"  . {t}" for t in agent.trace) or "  (nothing yet)")
            continue
        print("\nagent>\n" + agent.chat(message))
        if args.trace:
            print("\n" + "\n".join(f"  . {t}" for t in agent.trace))


if __name__ == "__main__":
    main()
