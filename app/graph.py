from langgraph.graph import END, START, StateGraph

from app.state import AgentState
from app.tools.action_tools import (
    assign_staff,
    check_sla,
    classify_complaint,
    create_ticket,
    log_escalation,
    send_whatsapp_reply,
)
from app.tools.lookup_tools import get_staff_by_role, identify_student


# --- Nodes ---

def identify_student_node(state: AgentState) -> dict:
    student = identify_student(state["whatsapp_number"])
    if not student:
        return {
            "student_id": None,
            "hostel_block": None,
            "room_number": None,
        }
    return {
        "student_id": student["id"],
        "hostel_block": student["hostel_block"],
        "room_number": student["room_number"],
    }


def classify_complaint_node(state: AgentState) -> dict:
    result = classify_complaint(state["raw_message"])
    requires_approval = result["requires_human_approval"]
    return {
        "category": result["category"],
        "priority": result["priority"],
        "requires_human_approval": requires_approval,
        "status": "awaiting_warden_approval" if requires_approval else "open",
        "pending_action": (
            f"Sensitive {result['category']} complaint requires warden approval."
            if requires_approval
            else None
        ),
    }


def human_approval_node(state: AgentState) -> dict:
    """Pause point for warden approval on sensitive complaints.

    In a live UI/CLI, a human sets `approved` to True or False before resuming.
    """
    return {
        "status": "awaiting_warden_approval",
        "pending_action": state.get("pending_action")
        or "Awaiting human warden approval.",
    }


def create_ticket_node(state: AgentState) -> dict:
    ticket = create_ticket(
        student_id=state.get("student_id") or "UNKNOWN",
        raw_message=state["raw_message"],
        category=state["category"] or "water",
        priority=state["priority"] or "medium",
    )
    return {
        "ticket_id": ticket["id"],
        "sla_due_at": ticket["sla_due_at"],
        "status": ticket["status"],
    }


def assign_staff_node(state: AgentState) -> dict:
    assignment = assign_staff(
        ticket_id=state["ticket_id"] or "",
        category=state["category"] or "water",
        hostel_block=state.get("hostel_block"),
    )
    if not assignment:
        return {"assigned_staff_id": None}
    return {
        "assigned_staff_id": assignment["assigned_staff_id"],
        "status": "assigned",
    }


def check_sla_node(state: AgentState) -> dict:
    result = check_sla(
        ticket_id=state["ticket_id"] or "",
        sla_due_at=state["sla_due_at"] or "",
    )
    return {"sla_breached": result["sla_breached"]}


def log_escalation_node(state: AgentState) -> dict:
    wardens = get_staff_by_role("warden")
    warden_id = wardens[0]["id"] if wardens else "STF-05"

    is_sensitive = state.get("requires_human_approval", False)
    event_type = "warden_approval_requested" if is_sensitive else "sla_breach"
    notes = (
        f"Sensitive {state.get('category')} complaint escalated for personal warden handling."
        if is_sensitive
        else f"SLA breached for ticket {state.get('ticket_id')}; escalated to warden."
    )

    log_escalation(
        ticket_id=state.get("ticket_id") or "PENDING",
        event_type=event_type,
        notified_staff_id=warden_id,
        notes=notes,
    )
    return {"status": "escalated"}


def send_reply_node(state: AgentState) -> dict:
    if state.get("requires_human_approval"):
        reply = (
            "Your complaint has been flagged as urgent and escalated directly to the "
            "hostel warden for personal review and immediate action."
        )
    else:
        reply = (
            f"Ticket {state.get('ticket_id')} created for your {state.get('category')} issue. "
            f"Assigned staff ID: {state.get('assigned_staff_id')}. "
            f"Expected SLA resolution by: {state.get('sla_due_at')}."
        )

    send_whatsapp_reply(state["whatsapp_number"], reply)
    return {"final_reply": reply}


# --- Routing functions ---

def route_after_classification(state: AgentState) -> str:
    if state.get("requires_human_approval"):
        return "approval"
    return "create_ticket"


def route_after_approval(state: AgentState) -> str:
    if state.get("approved") is True:
        return "log_escalation"
    return "end"


def route_after_sla(state: AgentState) -> str:
    if state.get("sla_breached"):
        return "log_escalation"
    return "send_reply"


# --- Build the graph ---

def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("identify_student", identify_student_node)
    workflow.add_node("classify_complaint", classify_complaint_node)
    workflow.add_node("approval", human_approval_node)
    workflow.add_node("create_ticket", create_ticket_node)
    workflow.add_node("assign_staff", assign_staff_node)
    workflow.add_node("check_sla", check_sla_node)
    workflow.add_node("log_escalation", log_escalation_node)
    workflow.add_node("send_reply", send_reply_node)

    workflow.add_edge(START, "identify_student")
    workflow.add_edge("identify_student", "classify_complaint")

    workflow.add_conditional_edges(
        "classify_complaint",
        route_after_classification,
        {
            "approval": "approval",
            "create_ticket": "create_ticket",
        },
    )

    workflow.add_conditional_edges(
        "approval",
        route_after_approval,
        {
            "log_escalation": "log_escalation",
            "end": END,
        },
    )

    workflow.add_edge("create_ticket", "assign_staff")
    workflow.add_edge("assign_staff", "check_sla")

    workflow.add_conditional_edges(
        "check_sla",
        route_after_sla,
        {
            "log_escalation": "log_escalation",
            "send_reply": "send_reply",
        },
    )

    workflow.add_edge("log_escalation", "send_reply")
    workflow.add_edge("send_reply", END)

    return workflow.compile()


graph = build_graph()


if __name__ == "__main__":
    initial_state: AgentState = {
        "messages": [],
        "whatsapp_number": "+919876543210",
        "raw_message": "No water supply in bathroom since 6 AM.",
        "student_id": None,
        "hostel_block": None,
        "room_number": None,
        "category": None,
        "priority": None,
        "requires_human_approval": False,
        "ticket_id": None,
        "assigned_staff_id": None,
        "status": "open",
        "sla_due_at": None,
        "sla_breached": False,
        "pending_action": None,
        "approved": None,
        "final_reply": None,
    }
    final_state = graph.invoke(initial_state)
    print("Status:", final_state["status"])
    print("Ticket ID:", final_state["ticket_id"])
    print("Assigned Staff:", final_state["assigned_staff_id"])
    print("Reply:", final_state["final_reply"])