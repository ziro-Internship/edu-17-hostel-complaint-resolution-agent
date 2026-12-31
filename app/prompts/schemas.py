from typing import Literal, Optional
from pydantic import BaseModel, Field

ComplaintCategory = Literal[
    "water",
    "electricity",
    "wifi",
    "food",
    "safety",
    "ragging",
    "harassment",
]

ComplaintPriority = Literal["low", "medium", "high", "critical"]


class ComplaintClassification(BaseModel):
    """Structured output schema for classifying a hostel complaint."""

    category: ComplaintCategory = Field(
        description="The primary hostel complaint category."
    )
    priority: ComplaintPriority = Field(
        description="Urgency level: low, medium, high, or critical."
    )
    requires_human_approval: bool = Field(
        description="True for safety, ragging, or harassment complaints that require personal warden handling."
    )
    summary: str = Field(
        description="A concise one-sentence summary of the student's issue."
    )


class AgentResolutionResponse(BaseModel):
    """Structured output schema for the agent's final response."""

    ticket_id: Optional[str] = Field(
        default=None,
        description="Generated ticket ID if created, otherwise None.",
    )
    category: ComplaintCategory
    status: Literal[
        "open",
        "assigned",
        "awaiting_warden_approval",
        "escalated",
        "resolved",
    ]
    assigned_staff_id: Optional[str] = Field(
        default=None,
        description="Assigned staff member ID if routed.",
    )
    requires_human_approval: bool
    reply_message: str = Field(
        description="The clear, polite WhatsApp reply drafted for the student."
    )