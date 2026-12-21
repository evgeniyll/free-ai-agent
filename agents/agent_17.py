#!/usr/bin/env python3
"""Agent #17 (army). Default provider: llm7."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import agent

AGENT_ID = 17
DEFAULT_PROVIDER = "llm7"

if __name__ == "__main__":
    if "--provider" not in sys.argv:
        sys.argv = [sys.argv[0], "--provider", DEFAULT_PROVIDER] + sys.argv[1:]
    os.environ.setdefault("AGENT_ID", str(AGENT_ID))
    sys.exit(agent.main())
