"""Your agent's tools (Days 6-7). Add each new tool to TOOLS."""
from app.tools.example_tool import lookup_record, send_message
from app.tools.lookup_tools import (
    get_sla_policy,
    get_staff_by_role,
    identify_student,
    search_complaints,
)

TOOLS = [
    lookup_record,
    send_message,
    identify_student,
    get_staff_by_role,
    get_sla_policy,
    search_complaints,
]

# Tools that change something in the real world need a human "yes" first (Day 11).
NEEDS_APPROVAL = {"send_message"}