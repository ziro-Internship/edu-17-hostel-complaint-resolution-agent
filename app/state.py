from typing import Annotated, Optional, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state passed between nodes in the Hostel Complaint Resolution Graph."""

    # Chat history
    messages: Annotated[list[AnyMessage], add_messages]

    # Input
    whatsapp_number: str
    raw_message: str

    # Identified student context
    student_id: Optional[str]
    hostel_block: Optional[str]
    room_number: Optional[str]

    # Classification & routing
    category: Optional[str]
    priority: Optional[str]
    requires_human_approval: bool

    # Ticket & staff assignment
    ticket_id: Optional[str]
    assigned_staff_id: Optional[str]
    status: str
    sla_due_at: Optional[str]
    sla_breached: bool

    # Human-in-the-loop
    pending_action: Optional[str]
    approved: Optional[bool]

    # Output
    final_reply: Optional[str]