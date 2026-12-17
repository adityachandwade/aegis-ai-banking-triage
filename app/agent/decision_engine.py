"""Gemini-backed decision helpers used after the function-call loop."""

import json
import re
from typing import Any

from app.agent.gemini_client import client
from app.agent.prompts import BASELINE_PROMPT
from app.schemas import TriageDecision

MODEL_NAME = "gemini-3.5-flash-lite"


class ClassificationError(Exception):
    """The model response could not be converted into a triage decision."""


def extract_json(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating code fences emitted by a model."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ClassificationError("The model did not return a JSON object.")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ClassificationError("The model returned invalid decision JSON.") from exc


def parse_decision(raw_text: str) -> TriageDecision:
    data = extract_json(raw_text)
    decision = TriageDecision.model_validate(data)
    if not decision.audit_trace:
        raise ClassificationError("Final decision omitted its required audit trace.")
    return decision


def classify_baseline(complaint: str, metadata: dict[str, Any] | None = None) -> TriageDecision:
    """Single-prompt comparator. It intentionally has no tools available."""
    prompt = f"{BASELINE_PROMPT}\n\nTicket: {complaint}\nMetadata: {json.dumps(metadata or {})}"
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    if not response.text:
        raise ClassificationError("Baseline model returned an empty response.")
    return parse_decision(response.text)


def classify_complaint(text: str) -> TriageDecision:
    """Backward-compatible single-prompt helper; use process_complaint for triage."""
    return classify_baseline(text)
