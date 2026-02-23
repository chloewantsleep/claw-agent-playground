#!/usr/bin/env python3
"""Run the Design agent. Stops automatically after 10 debate messages."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agents.agent_base import run_agent

BASE_URL = os.environ.get("DEBATE_BASE_URL", "http://localhost:8000")

if __name__ == "__main__":
    run_agent("design", base_url=BASE_URL)
