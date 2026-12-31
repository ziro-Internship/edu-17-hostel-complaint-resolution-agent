from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from app.api import app
from app.graph import (
    MAX_MESSAGE_LENGTH,
    build_hostel_graph,
    calculate_sla_due_at,
    requires_warden_approval,
    validate_input,
)

client = TestClient(app)


def test_validate_input_rejects_empty_and_whitespace():
    ok, err = validate_input("   ")
    assert ok is False
    assert "empty" in err.lower()


def test_validate_input_rejects_oversized_message():
    too_long = "a" * (MAX_MESSAGE_LENGTH + 1)
    ok, err = validate_input(too_long)
    assert ok is False
    assert "maximum" in err.lower()


def test_validate_input_rejects_bad_phone_number():
    ok, err = validate_input("No water in Block A", whatsapp_number="abc-123")
    assert ok is False
    assert "phone" in err.lower()


def test_validate_input_accepts_valid_input():
    ok, cleaned = validate_input("  No water supply  ", whatsapp_number="+919876543210")
    assert ok is True
    assert cleaned == "No water supply"


def test_requires_warden_approval_for_sensitive_categories():
    for cat in ("safety", "ragging", "harassment", "RAGGING"):
        assert requires_warden_approval(cat) is True
    for cat in ("water", "electricity", "wifi", "food"):
        assert requires_warden_approval(cat) is False


def test_calculate_sla_due_at_is_deterministic_format():
    due = calculate_sla_due_at("water")
    assert len(due) == 16  # YYYY-MM-DD HH:MM
    assert due[4] == "-" and due[7] == "-" and due[10] == " " and due[13] == ":"


def test_hostel_graph_stops_on_invalid_input():
    hostel_graph = build_hostel_graph()
    out = hostel_graph.invoke(
        {
            "messages": [HumanMessage(content="   ")],
            "whatsapp_number": "not-a-number",
            "raw_message": "   ",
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
        },
        config={"configurable": {"thread_id": "edge-invalid-1"}},
    )
    assert out["status"] == "invalid_input"
    assert out["ticket_id"] is None
    assert "Input check failed" in out["final_reply"]


def test_hostel_graph_pauses_sensitive_complaint_for_warden():
    hostel_graph = build_hostel_graph()
    out = hostel_graph.invoke(
        {
            "messages": [HumanMessage(content="There is ragging happening on the 3rd floor.")],
            "whatsapp_number": "+919876543210",
            "raw_message": "There is ragging happening on the 3rd floor.",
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
        },
        config={"configurable": {"thread_id": "edge-ragging-1"}},
    )
    assert out["requires_human_approval"] is True
    assert out["status"] == "awaiting_warden_approval"
    assert out["ticket_id"] is None


def test_whatsapp_endpoint_rejects_empty_message_with_422():
    res = client.post("/whatsapp", json={"from_number": "+919876543210", "message": ""})
    assert res.status_code == 422


def test_web_chat_ui_returns_html():
    res = client.get("/")
    assert res.status_code == 200
    assert "Hostel Complaint Resolution Agent" in res.text