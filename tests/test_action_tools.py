import csv
from pathlib import Path

import app.tools.action_tools as action_tools


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_classify_complaint_standard():
    result = action_tools.classify_complaint("No water supply in bathroom since morning.")
    assert result["category"] == "water"
    assert result["requires_human_approval"] is False


def test_classify_complaint_sensitive():
    result = action_tools.classify_complaint("Senior students are harassing freshers near the gate.")
    assert result["category"] in {"ragging", "harassment"}
    assert result["priority"] == "critical"
    assert result["requires_human_approval"] is True


def test_create_ticket_and_assign_staff(tmp_path, monkeypatch):
    monkeypatch.setattr(action_tools, "DATA_DIR", tmp_path)
    _write_csv(
        tmp_path / "complaints.csv",
        [
            "id",
            "student_id",
            "raw_message",
            "category",
            "priority",
            "status",
            "assigned_staff_id",
            "requires_human_approval",
            "created_at",
            "sla_due_at",
        ],
        [],
    )

    ticket = action_tools.create_ticket(
        student_id="STU-101",
        raw_message="Wi-Fi keeps disconnecting in Block A.",
        category="wifi",
        priority="medium",
        created_at="2026-12-20 10:00",
    )
    assert ticket["id"] == "TKT-2026-001"
    assert ticket["status"] == "open"
    assert ticket["requires_human_approval"] == "False"

    assignment = action_tools.assign_staff(
        ticket_id=ticket["id"],
        category="wifi",
        hostel_block="Block A",
    )
    assert assignment is not None
    assert assignment["role"] == "wifi_tech"


def test_check_sla_breached_and_on_time():
    on_time = action_tools.check_sla(
        ticket_id="TKT-2026-001",
        sla_due_at="2026-12-20 18:00",
        current_time="2026-12-20 16:00",
    )
    assert on_time["sla_breached"] is False

    breached = action_tools.check_sla(
        ticket_id="TKT-2026-001",
        sla_due_at="2026-12-20 18:00",
        current_time="2026-12-20 19:30",
    )
    assert breached["sla_breached"] is True


def test_log_escalation(tmp_path, monkeypatch):
    monkeypatch.setattr(action_tools, "DATA_DIR", tmp_path)
    _write_csv(
        tmp_path / "escalation_logs.csv",
        ["id", "ticket_id", "event_type", "notified_staff_id", "notes", "timestamp"],
        [],
    )

    log = action_tools.log_escalation(
        ticket_id="TKT-2026-001",
        event_type="sla_breach",
        notified_staff_id="STF-05",
        notes="SLA breached for wifi ticket.",
        timestamp="2026-12-20 19:35",
    )
    assert log["id"] == "LOG-001"
    assert log["event_type"] == "sla_breach"


def test_send_whatsapp_reply():
    res = action_tools.send_whatsapp_reply(
        whatsapp_number="+919876543210",
        message="Your ticket TKT-2026-001 has been assigned.",
    )
    assert res["sent"] is True
    assert res["channel"] == "whatsapp"
    assert res["to"] == "+919876543210"