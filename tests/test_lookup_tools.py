import csv
from pathlib import Path

from app.tools.lookup_tools import (
    get_sla_policy,
    get_staff_by_role,
    identify_student,
    search_complaints,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _first_row(filename: str) -> dict:
    with (DATA_DIR / filename).open("r", encoding="utf-8", newline="") as f:
        return next(csv.DictReader(f))


def test_identify_student_found():
    sample = _first_row("students.csv")
    result = identify_student(sample["whatsapp_number"])
    assert result is not None
    assert result["id"] == sample["id"]


def test_identify_student_not_found():
    assert identify_student("+910000000000") is None


def test_get_staff_by_role_warden():
    wardens = get_staff_by_role("warden")
    assert len(wardens) >= 1
    assert all(w["role"].lower() == "warden" for w in wardens)


def test_get_sla_policy_water():
    policy = get_sla_policy("water")
    assert policy is not None
    assert policy["category"] == "water"
    assert int(policy["resolution_hours"]) > 0


def test_get_sla_policy_unknown():
    assert get_sla_policy("unknown_category") is None


def test_search_complaints_by_student_and_category():
    sample = _first_row("complaints.csv")
    results = search_complaints(
        student_id=sample["student_id"],
        category=sample["category"],
    )
    assert len(results) >= 1
    assert any(r["id"] == sample["id"] for r in results)


def test_search_complaints_no_match():
    assert search_complaints(student_id="STU-99999") == []