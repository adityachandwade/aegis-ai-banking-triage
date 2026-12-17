from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


Category = Literal["UPI", "CARD", "ACCOUNT", "LOAN", "FRAUD", "KYC"]
Priority = Literal["P0", "P1", "P2"]
NextTool = Literal[
    "transaction_lookup",
    "similar_complaint_search",
    "generate_acknowledgement",
    "no_tool",
]


class TraceEvent(BaseModel):
    step: int
    event: str
    detail: str
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    tool_output: Optional[Dict[str, Any]] = None


class TriageDecision(BaseModel):
    category: Category
    priority: Priority
    next_tool: NextTool
    reasoning: str
    why: str
    confidence: float = Field(ge=0, le=1)
    audit_trace: List[str] = Field(default_factory=list)


class ComplaintRequest(BaseModel):
    complaint: str = Field(min_length=1)
    transaction_id: Optional[str] = None
    customer_name: str = "Customer"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TriageResponse(BaseModel):
    decision: TriageDecision
    tool_output: Optional[Dict[str, Any]] = None
    similar_cases: List[Dict[str, Any]] = Field(default_factory=list)
    reasoning_trace: List[TraceEvent]
    resolution: dict | None = None


class HealthResponse(BaseModel):
    status: str
