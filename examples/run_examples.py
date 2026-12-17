"""Run the ten sample tickets against the real tool-calling agent."""

import json
from pathlib import Path

from app.agent.orchestrator import process_complaint


for sample in json.loads((Path(__file__).parent / "recorded_tool_call_runs.json").read_text()):
    ticket = sample["input"]
    result = process_complaint(
        complaint=ticket["complaint"],
        transaction_id=ticket.get("transaction_id"),
        metadata=ticket.get("metadata"),
    )
    print(json.dumps(result.model_dump(), indent=2))
