import re
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.rag import search_hostel_policy
from app.state import AgentState
from app.tools import NEEDS_APPROVAL, TOOLS
from app.tools.action_tools import (
    assign_staff,
    check_sla,
    classify_complaint,
    create_ticket,
    log_escalation,
    send_whatsapp_reply,
)
from app.tools.lookup_tools import get_sla_policy, get_staff_by_role, identify_student

TOOLS_BY_NAME = {t.name if hasattr(t, "name") else t.__name__: t for t in TOOLS}

# --- Guardrails (input checks, deterministic SLA math, HITL enforcement) ---

MAX_MESSAGE_LENGTH = 2000
PHONE_PATTERN = re.compile(r"^\+?\d{10,15}$")
SENSITIVE_CATEGORIES = {"safety", "ragging", "harassment"}


def validate_input(message: str, whatsapp_number: Optional[str] = None) -> tuple[bool, str]:
    """Validate incoming message text and optional WhatsApp number before tool execution."""
    cleaned = (message or "").strip()
    if not cleaned:
        return False, "Message cannot be empty."
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        return False, f"Message exceeds maximum allowed length of {MAX_MESSAGE_LENGTH} characters."
    if whatsapp_number:
        normalized = re.sub(r"[\s\-()]", "", whatsapp_number)
        if not PHONE_PATTERN.match(normalized):
            return False, "Invalid WhatsApp phone number format."
    return True, cleaned


def calculate_sla_due_at(category: str, created_at: Optional[datetime] = None) -> str:
    """Deterministically compute the SLA deadline in Python (no LLM maths)."""
    policy = get_sla_policy(category)
    hours = int(policy["resolution_hours"]) if policy else 12
    base_dt = created_at or datetime.now()
    return (base_dt + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M")


def requires_warden_approval(category: Optional[str]) -> bool:
    """Enforce mandatory human approval for sensitive hostel categories."""
    return (category or "").strip().lower() in SENSITIVE_CATEGORIES


# --- Hostel complaint nodes (RAG + guardrails + workflow) ---

def identify_student_node(state: AgentState) -> dict:
    whatsapp = state.get("whatsapp_number") or ""
    raw_msg = state.get("raw_message") or ""
    if not raw_msg and state.get("messages"):
        raw_msg = str(state["messages"][-1].content)

    is_valid, result = validate_input(raw_msg, whatsapp_number=whatsapp or None)
    if not is_valid:
        return {
            "raw_message": raw_msg,
            "status": "invalid_input",
            "final_reply": f"Input check failed: {result}",
            "messages": [AIMessage(content=f"Input check failed: {result}")],
        }

    student = identify_student(whatsapp) if whatsapp else None
    updates: dict = {"raw_message": result}
    if not student:
        updates.update(
            {
                "student_id": None,
                "hostel_block": None,
                "room_number": None,
            }
        )
    else:
        updates.update(
            {
                "student_id": student["id"],
                "hostel_block": student["hostel_block"],
                "room_number": student["room_number"],
            }
        )
    return updates


def classify_complaint_node(state: AgentState) -> dict:
    raw_msg = state.get("raw_message") or ""
    result = classify_complaint(raw_msg)
    category = result["category"]
    needs_approval = requires_warden_approval(category) or result["requires_human_approval"]
    return {
        "category": category,
        "priority": result["priority"],
        "requires_human_approval": needs_approval,
        "status": "awaiting_warden_approval" if needs_approval else "open",
        "pending_action": (
            f"Sensitive {category} complaint requires warden approval."
            if needs_approval
            else None
        ),
    }


def retrieve_policy_node(state: AgentState) -> dict:
    """Retrieve relevant hostel handbook sections using local RAG."""
    query = f"{state.get('category', '')} {state.get('raw_message', '')}"
    matches = search_hostel_policy(query, top_k=2)
    if not matches:
        return {"policy_context": None}

    formatted = "\n\n".join(
        f"[{section['title']}]\n{section['content']}" for section in matches
    )
    return {"policy_context": formatted}


def human_approval_node(state: AgentState) -> dict:
    """Pause point for mandatory human warden approval on sensitive complaints."""
    return {
        "status": "awaiting_warden_approval",
        "pending_action": state.get("pending_action")
        or "Awaiting human warden approval.",
    }


def create_ticket_node(state: AgentState) -> dict:
    category = state.get("category") or "water"
    ticket = create_ticket(
        student_id=state.get("student_id") or "UNKNOWN",
        raw_message=state.get("raw_message") or "",
        category=category,
        priority=state.get("priority") or "medium",
    )
    # Double-check SLA deadline deterministically in Python (no LLM maths)
    sla_due_at = ticket.get("sla_due_at") or calculate_sla_due_at(category)
    return {
        "ticket_id": ticket["id"],
        "sla_due_at": sla_due_at,
        "status": ticket["status"],
    }


def assign_staff_node(state: AgentState) -> dict:
    assignment = assign_staff(
        ticket_id=state.get("ticket_id") or "",
        category=state.get("category") or "water",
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
        ticket_id=state.get("ticket_id") or "",
        sla_due_at=state.get("sla_due_at") or "",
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
    policy_note = ""
    if state.get("policy_context"):
        first_section = state["policy_context"].splitlines()[0]
        policy_note = f" Policy reference: {first_section}."

    if state.get("requires_human_approval"):
        reply = (
            "Your complaint has been flagged as urgent and escalated directly to the "
            "hostel warden for personal review and immediate action."
            f"{policy_note}"
        )
    else:
        reply = (
            f"Ticket {state.get('ticket_id')} created for your {state.get('category')} issue. "
            f"Assigned staff ID: {state.get('assigned_staff_id')}. "
            f"Expected SLA resolution by: {state.get('sla_due_at')}."
            f"{policy_note}"
        )

    if state.get("whatsapp_number"):
        send_whatsapp_reply(state["whatsapp_number"], reply)
    return {
        "final_reply": reply,
        "messages": [AIMessage(content=reply)],
    }


def route_after_identify(state: AgentState) -> str:
    if state.get("status") == "invalid_input":
        return "end"
    return "classify_complaint"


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


# --- LLM tool-calling graph (used by FastAPI /chat & /approve and CI tests) ---

def _build_llm_graph(llm, checkpointer=None):
    bound = llm.bind_tools(TOOLS) if hasattr(llm, "bind_tools") else llm

    def agent_node(state: AgentState):
        # Input guardrail: reject oversized messages before invoking the LLM
        messages = state.get("messages") or []
        if messages:
            last_text = str(messages[-1].content)
            is_valid, err = validate_input(last_text)
            if not is_valid:
                return {
                    "messages": [AIMessage(content=f"Input check failed: {err}")],
                    "pending_action": None,
                }
        return {"messages": [bound.invoke(messages)], "pending_action": None}

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            for call in last.tool_calls:
                if call["name"] in NEEDS_APPROVAL and state.get("approved") is not True:
                    return "await_approval"
            return "tools"
        return END

    def await_approval_node(state: AgentState):
        last = state["messages"][-1]
        call = next(c for c in last.tool_calls if c["name"] in NEEDS_APPROVAL)
        return {
            "pending_action": {
                "name": call["name"],
                "args": call.get("args", {}),
                "id": call.get("id"),
            }
        }

    def tool_node(state: AgentState):
        last = state["messages"][-1]
        outputs = []
        for call in last.tool_calls:
            name = call["name"]
            args = call.get("args", {})
            fn = TOOLS_BY_NAME.get(name)
            if fn is None:
                res = f"Unknown tool: {name}"
            elif hasattr(fn, "invoke"):
                res = fn.invoke(args)
            else:
                res = fn(**args)
            outputs.append(ToolMessage(content=str(res), tool_call_id=call["id"]))
        return {"messages": outputs, "pending_action": None, "approved": None}

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("await_approval", await_approval_node)
    workflow.add_node("tools", tool_node)
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {"await_approval": "await_approval", "tools": "tools", END: END},
    )
    workflow.add_edge("await_approval", END)
    workflow.add_edge("tools", "agent")
    return workflow.compile(checkpointer=checkpointer or MemorySaver())


# --- Public builders ---

def build_graph(llm=None, checkpointer=None):
    if llm is None:
        from app.llm import OfflineLLM
        llm = OfflineLLM()
    return _build_llm_graph(llm, checkpointer=checkpointer)


def build_hostel_graph(checkpointer=None):
    workflow = StateGraph(AgentState)

    workflow.add_node("identify_student", identify_student_node)
    workflow.add_node("classify_complaint", classify_complaint_node)
    workflow.add_node("retrieve_policy", retrieve_policy_node)
    workflow.add_node("approval", human_approval_node)
    workflow.add_node("create_ticket", create_ticket_node)
    workflow.add_node("assign_staff", assign_staff_node)
    workflow.add_node("check_sla", check_sla_node)
    workflow.add_node("log_escalation", log_escalation_node)
    workflow.add_node("send_reply", send_reply_node)

    workflow.add_edge(START, "identify_student")
    workflow.add_conditional_edges(
        "identify_student",
        route_after_identify,
        {
            "classify_complaint": "classify_complaint",
            "end": END,
        },
    )
    workflow.add_edge("classify_complaint", "retrieve_policy")

    workflow.add_conditional_edges(
        "retrieve_policy",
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

    return workflow.compile(checkpointer=checkpointer or MemorySaver())


graph = build_graph()


if __name__ == "__main__":
    hostel_graph = build_hostel_graph()
    config = {"configurable": {"thread_id": "student-demo-1"}}
    initial_state: AgentState = {
        "messages": [HumanMessage(content="No water supply in bathroom since 6 AM.")],
        "whatsapp_number": "+919876543210",
        "raw_message": "No water supply in bathroom since 6 AM.",
        "student_id": None,
        "hostel_block": None,
        "room_number": None,
        "category": None,
        "priority": None,
        "requires_human_approval": False,
        "policy_context": None,
        "ticket_id": None,
        "assigned_staff_id": None,
        "status": "open",
        "sla_due_at": None,
        "sla_breached": False,
        "pending_action": None,
        "approved": None,
        "final_reply": None,
    }
    final_state = hostel_graph.invoke(initial_state, config=config)
    print("Status:", final_state["status"])
    print("Ticket ID:", final_state["ticket_id"])
    print("SLA Due:", final_state["sla_due_at"])
    print("Reply:", final_state["final_reply"])