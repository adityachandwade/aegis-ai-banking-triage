# AEGIS: Tool-Calling Banking Complaint Triage Agent

AEGIS turns a free-text banking complaint plus optional details (customer name,
transaction ID) into an **auditable triage decision**. It uses Gemini function
calling: the model chooses one of the declared tools, the chosen Python function
actually runs, and its real output is fed back to the model before the final
decision is returned. Every step is visible in a trace.

On top of the decision, AEGIS suggests a **resolution grounded in bank policy**
(retrieval over `database/policies.md`) and lets a human agent **review, edit
and approve** it.

![AEGIS dashboard](screenshots/01_home.png)

## Screenshots

**Critical fraud complaint.** A `P0` ticket is flagged for immediate escalation,
with the category, the tool the agent chose, its confidence and a
policy-based resolution.

![Critical fraud overview](screenshots/02_critical_fraud_overview.png)

**UPI payment failure.** The agent looks up the transaction and suggests the
next step from the matching policy, citing the policy it used.

![UPI overview and suggested resolution](screenshots/03_upi_overview_resolution.png)

**Human review.** An agent can edit the suggested resolution and approve it.
The decision pipeline shows which steps ran.

![Agent review and decision pipeline](screenshots/04_agent_review_pipeline.png)

## What it does

1. **Classifies** the complaint (`UPI`, `CARD`, `ACCOUNT`, `LOAN`, `FRAUD`, `KYC`)
   and assigns a priority (`P0` critical, `P1` high, `P2` normal) with a
   confidence score.
2. **Selects and runs one tool** (or none) and records exactly what was called,
   with which arguments, and what came back.
3. **Suggests a resolution** from the bank's policy document, with its sources.
4. **Supports human review**: an agent can edit and approve the suggested
   resolution, and approved reviews are saved.
5. **Explains itself**: reasoning, a customer-safe audit trace, and a full
   machine-readable event trace.

## Architecture

```mermaid
flowchart LR
    U[Streamlit dashboard] -->|POST /triage + X-API-Key| A[FastAPI backend]
    A --> V[Validation and size limit]
    V --> O[Orchestrator: Gemini function calling]
    O -->|selects one| T1[transaction_lookup]
    O -->|selects one| T2[similar_complaint_search]
    O -->|selects one| T3[generate_acknowledgement]
    O --> D[Structured decision]
    A --> R[Policy retrieval: embeddings over policies.md]
    R --> S[Suggested resolution]
    D --> U
    S --> U
    U --> H[Agent review and approval]
```

## Real callable tools

1. `transaction_lookup(transaction_id)` reads the local transaction database.
2. `similar_complaint_search(query, top_k)` runs TF-IDF similarity search over
   resolved historical complaints.
3. `generate_acknowledgement(customer_name, category, priority)` produces a
   customer-facing response.

The orchestrator turns off the SDK's automatic function execution so it can
record the model's selected function, arguments and returned value in the
visible trace. It allows **at most one function call per ticket** and checks
that `next_tool` matches the function actually called. The model may return
`no_tool` only if it did not call a function. Transient Gemini server errors
are retried.

## Policy-based resolution (RAG)

`database/policies.md` holds the bank's handling policies (UPI failures,
unauthorized transactions, declined cards, duplicate EMI, KYC, lost or stolen
cards). Each policy section is embedded with `gemini-embedding-001`; the most
relevant sections for a complaint are retrieved and passed to the model, which
writes a resolution and cites its sources. If retrieval or generation fails,
triage still works and the resolution is marked for human review.

## API

`POST /triage`:

```json
{
  "complaint": "Money was deducted but the receiver did not get my UPI payment.",
  "transaction_id": "TXN1002",
  "customer_name": "Asha",
  "metadata": {"channel": "mobile app"}
}
```

Returns a structured `decision` with required `category`, `priority`,
`next_tool`, `reasoning` and `why` fields, plus `confidence`, a customer-safe
`audit_trace`, the selected tool's real `tool_output`, `similar_cases`, a
machine-readable `reasoning_trace` of agent events, and a policy-based
`resolution`.

`GET /health` returns `{"status": "AEGIS API Running"}` and needs no key.

Interactive docs are available at `/docs`.

## Dashboard

The Streamlit dashboard offers example complaints, a live backend status
indicator, and these tabs: **Overview** (priority, category, selected tool,
confidence, decision pipeline, acknowledgement, JSON report download),
**Reasoning**, **Transaction & Similar Cases**, **Trace**, and **Analytics**.
The sidebar keeps session stats and recent analyses. Critical (`P0`)
complaints are flagged for immediate escalation.

## Security

- API key authentication on `/triage` (`X-API-Key`, compared in constant time)
- Strict input validation: complaint length, transaction ID format, safe
  customer names, bounded metadata
- Request-size limit (16 KB)
- Dashboard output is HTML-escaped; the backend URL is not user-editable by
  default, so the API key can't be sent to another server

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your key (never commit it):

```
GEMINI_API_KEY=your-key
```

Start the backend, then the dashboard in a second terminal:

```bash
uvicorn app.main:app --reload
streamlit run streamlit_app.py
```

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | backend | Gemini access (required) |
| `AEGIS_API_KEY` | backend and dashboard | shared key for `/triage`; if unset, the API is open and logs a warning |
| `AEGIS_API_URL` | dashboard | backend URL (default `http://127.0.0.1:8000`) |
| `AEGIS_SHOW_SETTINGS` | dashboard | set to `1` to show the backend URL box (local use) |

## Tests and examples

```bash
python -m unittest discover -s tests
```

Tests cover the orchestrator protocol (only the model-selected function runs,
its result is returned to the model, and the final tool name is validated) and
the similarity search.

`examples/recorded_tool_call_runs.json` contains ten diverse tickets with
structured outputs and visible audit traces. To run the same inputs against a
configured Gemini key:

```bash
python -m examples.run_examples
```

The optional `classify_baseline` helper in `app/agent/decision_engine.py` is a
single-prompt, no-tools comparator for evaluation experiments.

## Project layout

```
app/
  agent/      orchestrator, prompts, decision engine, policy resolution
  tools/      transaction lookup, similarity search, acknowledgement, policy retrieval
  api/        FastAPI routes
  schemas.py  request and response models
  security.py API key check
database/     transactions, historical complaints, policies
tests/        unit tests
examples/     recorded runs and runner
screenshots/  dashboard screenshots used in this README
streamlit_app.py, ui_theme.py, review.py   dashboard
```

## Limitations

This is a demo-grade system:

- Shared API key only; there are no per-user accounts
- Transaction lookup is not tied to a customer identity
- Saved reviews go to a local file (`reviews.jsonl`), which many hosts reset on
  restart
- The data (5 transactions, 10 historical complaints, 6 policies) is sample data
- Triage and resolutions are decision support for a human agent, not final
  banking decisions
