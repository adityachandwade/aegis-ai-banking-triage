from typing import Any, Dict, List, Literal, Optional

import re

from pydantic import BaseModel, Field, field_validator

TXN_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{3,20}$")
NAME_PATTERN = re.compile(r"^[^<>{}\[\]\\|`$]{1,80}$")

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
    complaint: str = Field(min_length=1, max_length=2000)
    transaction_id: Optional[str] = Field(default=None, max_length=20)
    customer_name: str = Field(default="Customer", max_length=80)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("complaint")
    @classmethod
    def complaint_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("complaint must not be blank")
        return value

    @field_validator("transaction_id")
    @classmethod
    def clean_transaction_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        value = value.strip().upper()
        if not TXN_ID_PATTERN.match(value):
            raise ValueError("transaction_id must be 3-20 letters, digits or hyphens")
        return value

    @field_validator("customer_name")
    @classmethod
    def clean_customer_name(cls, value: str) -> str:
        value = value.strip() or "Customer"
        if not NAME_PATTERN.match(value):
            raise ValueError("customer_name contains invalid characters")
        return value

    @field_validator("metadata")
    @classmethod
    def small_metadata(cls, value: Dict[str, Any]) -> Dict[str, Any]:
        if len(value) > 10:
            raise ValueError("metadata may have at most 10 keys")
        return value


class TriageResponse(BaseModel):
    decision: TriageDecision
    tool_output: Optional[Dict[str, Any]] = None
    similar_cases: List[Dict[str, Any]] = Field(default_factory=list)
    reasoning_trace: List[TraceEvent]
    resolution: dict | None = None


class HealthResponse(BaseModel):
    status: str
