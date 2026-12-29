"""Run with python -m replaylab.example from the repository root."""

from .scheduler import explore
from .schema import load, submit


def main():
    captured = [
        {"id": "billing", "steps": [{"id": "A1", "tool": "refund", "value": 900}]}
    ]
    scenario = submit(load("lost-ack"), captured)
    trace = explore(scenario, "fixed", "fixed")["runs"][0]
    print(trace["final"]["ledger"], trace["hits"], trace["failure"])


if __name__ == "__main__":
    main()
