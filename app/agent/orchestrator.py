"""A real Gemini function-calling loop for banking-ticket triage."""

import json
from typing import Any, Callable

from google.genai import types

from app.agent.decision_engine import ClassificationError, MODEL_NAME, parse_decision
from app.agent.gemini_client import client
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.resolution import suggest_resolution
from app.schemas import TraceEvent, TriageResponse
from app.tools import (
    generate_acknowledgement,
    similar_complaint_search,
    transaction_lookup,
)


TOOL_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "transaction_lookup": transaction_lookup,
    "similar_complaint_search": similar_complaint_search,
    "generate_acknowledgement": generate_acknowledgement,
}

TRIAGE_TOOL = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="transaction_lookup",
            description="Look up a specific known transaction ID before routing a payment dispute.",
            parameters_json_schema={
                "type": "object",
                "properties": {"transaction_id": {"type": "string"}},
                "required": ["transaction_id"],
            },
        ),
        types.FunctionDeclaration(
            name="similar_complaint_search",
            description="Search resolved historical tickets for comparable cases and their resolutions.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 5},
                },
                "required": ["query"],
            },
        ),
        types.FunctionDeclaration(
            name="generate_acknowledgement",
            description="Draft a customer acknowledgement for a clear, safely received ticket.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string"},
                    "category": {"type": "string"},
                    "priority": {"type": "string"},
                },
                "required": ["customer_name", "category", "priority"],
            },
        ),
    ]
)


def _as_jsonable(value: Any) -> dict[str, Any]:
    """Wrap non-dict tool results so every trace event has a JSON object."""
    return value if isinstance(value, dict) else {"result": value}


def _ticket_contents(complaint: str, metadata: dict[str, Any]) -> str:
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Ticket text: {complaint}\n"
        f"Metadata: {json.dumps(metadata, ensure_ascii=False)}"
    )


def process_complaint(
    complaint: str,
    transaction_id: str | None = None,
    customer_name: str = "Customer",
    metadata: dict[str, Any] | None = None,
) -> TriageResponse:
    """Ask Gemini to select and invoke one real function, then return JSON.

    Function calling is deliberately manual (automatic function calling is
    disabled): this makes the exact selected call and its returned value part
    of the API's visible audit trail.
    """
    if not complaint.strip():
        raise ClassificationError("Complaint text is empty.")

    # Retrieval supports the dashboard independently of the tool chosen for
    # triage, so users always receive relevant historical precedents.
    similar_cases = similar_complaint_search(complaint)
    ticket_metadata = dict(metadata or {})
    if transaction_id:
        ticket_metadata["transaction_id"] = transaction_id
    ticket_metadata.setdefault("customer_name", customer_name)
    trace = [
        TraceEvent(
            step=1,
            event="input_received",
            detail="Received free-text ticket and optional metadata.",
        )
    ]
    config = types.GenerateContentConfig(
        tools=[TRIAGE_TOOL],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0,
    )
    contents: list[Any] = [_ticket_contents(complaint, ticket_metadata)]
    response = client.models.generate_content(model=MODEL_NAME, contents=contents, config=config)
    function_calls = list(response.function_calls or [])
    tool_output: dict[str, Any] | None = None

    if function_calls:
        if len(function_calls) != 1:
            raise ClassificationError("Agent attempted more than one tool call.")
        call = function_calls[0]
        if call.name not in TOOL_FUNCTIONS:
            raise ClassificationError(f"Agent requested an unknown tool: {call.name}")
        arguments = dict(call.args or {})
        # Keep customer identity from the request authoritative when drafting.
        if call.name == "generate_acknowledgement":
            arguments["customer_name"] = customer_name
        trace.append(
            TraceEvent(
                step=2,
                event="tool_selected",
                detail="The model selected this tool based on the ticket.",
                tool_name=call.name,
                tool_input=arguments,
            )
        )
        try:
            tool_output = _as_jsonable(TOOL_FUNCTIONS[call.name](**arguments))
        except (TypeError, ValueError) as exc:
            tool_output = {"error": str(exc)}
        trace.append(
            TraceEvent(
                step=3,
                event="tool_completed",
                detail="Recorded the real function result for the final triage decision.",
                tool_name=call.name,
                tool_input=arguments,
                tool_output=tool_output,
            )
        )
        contents.extend([
            response.candidates[0].content,
            types.Content(
                role="user",
                parts=[types.Part.from_function_response(name=call.name, response=tool_output)],
            ),
        ])
                # The one allowed call is used up, so block further tool calls.
        final_config = config.model_copy(update={
            "tool_config": types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(mode="NONE")
            )
        })
        response = client.models.generate_content(model=MODEL_NAME, contents=contents, config=final_config)

    if response.function_calls:
        raise ClassificationError("Agent attempted an additional tool call after the allowed call.")
    if not response.text:
        raise ClassificationError("Agent did not return a final decision.")
    decision = parse_decision(response.text)
    if function_calls and decision.next_tool != function_calls[0].name:
        raise ClassificationError("Final decision does not match the tool the agent called.")
    if not function_calls and decision.next_tool != "no_tool":
        raise ClassificationError("Final decision named a tool that was not called.")
    trace.append(
        TraceEvent(
            step=len(trace) + 1,
            event="decision_finalized",
            detail="Validated category, priority, next tool, reasoning, why, and audit trace.",
        )
    )

    # RAG: suggest a resolution from policy documents. Triage still works if it fails.
    try:
        resolution = suggest_resolution(complaint)
    except Exception as error:
        print("RAG failed:", error)
        resolution = None

    return TriageResponse(
        decision=decision,
        tool_output=tool_output,
        similar_cases=similar_cases,
        reasoning_trace=trace,
        resolution=resolution,
    )