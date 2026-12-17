# AEGIS — Tool-Calling Banking Triage Agent

AEGIS turns a free-text banking ticket plus optional metadata into an auditable
triage decision. It uses Gemini function calling: the model selects one of the
declared functions, the selected Python function is run, and its real output is
fed back to the model before the final decision is returned.

## Decision contract

`POST /triage` accepts:

```json
{
  "complaint": "Money was deducted but the receiver did not get my UPI payment.",
  "transaction_id": "TXN1002",
  "customer_name": "Asha",
  "metadata": {"channel": "mobile app"}
}
```

It returns a structured `decision` with required `category`, `priority`,
`next_tool`, `reasoning`, and `why` fields, plus `confidence`, a customer-safe
`audit_trace`, the selected tool's real `tool_output`, and a machine-readable
`reasoning_trace` of agent events.

Categories are `UPI`, `CARD`, `ACCOUNT`, `LOAN`, `FRAUD`, and `KYC`. Priorities
are `P0` (critical), `P1` (high), and `P2` (normal).

## Real callable tools

1. `transaction_lookup(transaction_id)` reads the local transaction database.
2. `similar_complaint_search(query, top_k)` performs TF-IDF similarity search
   over resolved historical complaints.
3. `generate_acknowledgement(customer_name, category, priority)` produces a
   customer response.

The orchestrator disables SDK automatic function execution so it can record the
model's selected function, arguments, and returned value in the visible trace.
It permits at most one function call per ticket and validates that `next_tool`
matches the function actually called. The model may return `no_tool` only if it
did not call a function.

## Run

```bash
pip install -r requirements.txt
```

Set `GEMINI_API_KEY` in `.env`, then start the API:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the API, or run the optional dashboard:

```bash
streamlit run streamlit_app.py
```

## Tests and examples

`tests/test_orchestrator.py` mocks the model protocol and verifies that only the
function selected by the model is executed, its result is returned to the
model, and the final tool name is validated.

`examples/recorded_tool_call_runs.json` contains ten diverse tickets with
recorded structured outputs and visible audit traces. To run the same inputs
against a configured Gemini key:

```bash
python examples/run_examples.py
```

The optional `classify_baseline` helper in `app/agent/decision_engine.py` is a
single-prompt, no-tools comparator for evaluation experiments.
