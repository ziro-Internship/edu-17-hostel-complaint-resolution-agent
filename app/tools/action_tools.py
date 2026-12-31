import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from app.tools.lookup_tools import get_sla_policy, get_staff_by_role

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

SENSITIVE_CATEGORIES = {"safety", "ragging", "harassment"}

CATEGORY_KEYWORDS = {
    "ragging": ["ragging", "senior", "fresher", "bullied", "bullying"],
    "harassment": ["harass", "stalk", "knocking", "threat", "abuse", "inappropriate"],
    "safety": ["gate lock", "broken lock", "staircase", "dark corridor", "fire", "unsafe", "emergency", "security"],
    "electricity": ["power", "electricity", "fan", "light", "spark", "short circuit", "switch", "socket"],
    "water": ["water", "tap", "leak", "bathroom", "washroom", "geyser", "flush", "pipe"],
    "wifi": ["wifi", "wi-fi", "internet", "network", "router", "speed", "disconnect"],
    "food": ["food", "mess", "dal", "breakfast", "lunch", "dinner", "meal", "cooler", "hygiene"],
}

ROLE_FOR_CATEGORY = {
    "water": "plumber",
    "electricity": "electrician",
    "wifi": "wifi_tech",
    "food": "mess_supervisor",
    "safety": "warden",
    "ragging": "warden",
    "harassment": "warden",
}


def _read_csv(filename: str) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(filename: str, rows: list[dict], fieldnames: list[str]) -> None:
    path = DATA_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def classify_complaint(raw_message: str) -> dict:
    """Classify a complaint message and flag sensitive cases for human approval."""
    text = raw_message.strip().lower()
    detected_category = "water"

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            detected_category = category
            break

    policy = get_sla_policy(detected_category)
    priority = policy["default_priority"] if policy else "medium"
    requires_human_approval = detected_category in SENSITIVE_CATEGORIES

    return {
        "category": detected_category,
        "priority": priority,
        "requires_human_approval": requires_human_approval,
    }


def create_ticket(
    student_id: str,
    raw_message: str,
    category: str,
    priority: str,
    created_at: Optional[str] = None,
) -> dict:
    """Create a new complaint ticket in complaints.csv with an SLA due date."""
    rows = _read_csv("complaints.csv")
    fieldnames = [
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
    ]
    if rows:
        fieldnames = list(rows[0].keys())

    next_num = len(rows) + 1
    ticket_id = f"TKT-2026-{next_num:03d}"
    policy = get_sla_policy(category)
    resolution_hours = int(policy["resolution_hours"]) if policy else 12

    base_dt = (
        datetime.strptime(created_at, "%Y-%m-%d %H:%M")
        if created_at
        else datetime.now()
    )
    due_dt = base_dt + timedelta(hours=resolution_hours)
    is_sensitive = category.strip().lower() in SENSITIVE_CATEGORIES

    ticket = {
        "id": ticket_id,
        "student_id": student_id,
        "raw_message": raw_message,
        "category": category.strip().lower(),
        "priority": priority.strip().lower(),
        "status": "awaiting_warden_approval" if is_sensitive else "open",
        "assigned_staff_id": "",
        "requires_human_approval": str(is_sensitive),
        "created_at": base_dt.strftime("%Y-%m-%d %H:%M"),
        "sla_due_at": due_dt.strftime("%Y-%m-%d %H:%M"),
    }

    rows.append(ticket)
    _write_csv("complaints.csv", rows, fieldnames)
    return ticket


def assign_staff(
    ticket_id: str,
    category: str,
    hostel_block: Optional[str] = None,
) -> Optional[dict]:
    """Assign an active staff member matching the category role and hostel block."""
    target_role = ROLE_FOR_CATEGORY.get(category.strip().lower(), "warden")
    candidates = get_staff_by_role(target_role, hostel_block=hostel_block)
    if not candidates:
        candidates = get_staff_by_role(target_role)
    if not candidates:
        return None

    assigned = candidates[0]
    rows = _read_csv("complaints.csv")
    if rows:
        fieldnames = list(rows[0].keys())
        for row in rows:
            if row.get("id") == ticket_id:
                row["assigned_staff_id"] = assigned["id"]
                if row.get("status") == "open":
                    row["status"] = "assigned"
                break
        _write_csv("complaints.csv", rows, fieldnames)

    return {
        "ticket_id": ticket_id,
        "assigned_staff_id": assigned["id"],
        "assigned_staff_name": assigned["name"],
        "role": assigned["role"],
    }


def check_sla(ticket_id: str, sla_due_at: str, current_time: Optional[str] = None) -> dict:
    """Check whether a ticket has breached its SLA deadline."""
    due_dt = datetime.strptime(sla_due_at, "%Y-%m-%d %H:%M")
    now_dt = (
        datetime.strptime(current_time, "%Y-%m-%d %H:%M")
        if current_time
        else datetime.now()
    )
    sla_breached = now_dt > due_dt

    return {
        "ticket_id": ticket_id,
        "sla_due_at": sla_due_at,
        "checked_at": now_dt.strftime("%Y-%m-%d %H:%M"),
        "sla_breached": sla_breached,
    }


def log_escalation(
    ticket_id: str,
    event_type: str,
    notified_staff_id: str,
    notes: str,
    timestamp: Optional[str] = None,
) -> dict:
    """Record an SLA breach or warden approval event in escalation_logs.csv."""
    rows = _read_csv("escalation_logs.csv")
    fieldnames = [
        "id",
        "ticket_id",
        "event_type",
        "notified_staff_id",
        "notes",
        "timestamp",
    ]
    if rows:
        fieldnames = list(rows[0].keys())

    log_entry = {
        "id": f"LOG-{len(rows) + 1:03d}",
        "ticket_id": ticket_id,
        "event_type": event_type,
        "notified_staff_id": notified_staff_id,
        "notes": notes,
        "timestamp": timestamp or datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    rows.append(log_entry)
    _write_csv("escalation_logs.csv", rows, fieldnames)
    return log_entry


def send_whatsapp_reply(whatsapp_number: str, message: str) -> dict:
    """Simulate sending a WhatsApp message back to a student."""
    return {
        "sent": True,
        "channel": "whatsapp",
        "to": whatsapp_number.strip(),
        "message": message.strip(),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }