import csv
from pathlib import Path
from typing import Optional

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_csv(filename: str) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def identify_student(whatsapp_number: str) -> Optional[dict]:
    """Look up a hostel student by their registered WhatsApp number."""
    target = whatsapp_number.strip()
    for row in _read_csv("students.csv"):
        if row.get("whatsapp_number", "").strip() == target:
            return row
    return None


def get_staff_by_role(role: str, hostel_block: Optional[str] = None) -> list[dict]:
    """Find active staff members matching a role and optional hostel block."""
    target_role = role.strip().lower()
    target_block = hostel_block.strip().lower() if hostel_block else None

    matches = []
    for row in _read_csv("staff.csv"):
        is_active = str(row.get("active", "")).strip().lower() == "true"
        role_match = row.get("role", "").strip().lower() == target_role
        assigned_block = row.get("assigned_block", "").strip().lower()
        block_match = (
            target_block is None
            or assigned_block == "all"
            or assigned_block == target_block
        )
        if is_active and role_match and block_match:
            matches.append(row)
    return matches


def get_sla_policy(category: str) -> Optional[dict]:
    """Retrieve the SLA policy for a given complaint category."""
    target = category.strip().lower()
    for row in _read_csv("sla_policies.csv"):
        if row.get("category", "").strip().lower() == target:
            return row
    return None


def search_complaints(
    student_id: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """Search complaints by optional student_id, category, or status."""
    results = []
    for row in _read_csv("complaints.csv"):
        if student_id and row.get("student_id", "").strip() != student_id.strip():
            continue
        if category and row.get("category", "").strip().lower() != category.strip().lower():
            continue
        if status and row.get("status", "").strip().lower() != status.strip().lower():
            continue
        results.append(row)
    return results