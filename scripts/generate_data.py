import csv
import os
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker("en_IN")
random.seed(42)

os.makedirs("data", exist_ok=True)

# 1. SLA Policies
sla_policies = [
    {"category": "water", "default_priority": "high", "resolution_hours": 6, "escalate_to_role": "warden"},
    {"category": "electricity", "default_priority": "high", "resolution_hours": 4, "escalate_to_role": "warden"},
    {"category": "wifi", "default_priority": "medium", "resolution_hours": 24, "escalate_to_role": "warden"},
    {"category": "food", "default_priority": "medium", "resolution_hours": 12, "escalate_to_role": "warden"},
    {"category": "ragging", "default_priority": "critical", "resolution_hours": 1, "escalate_to_role": "warden"},
    {"category": "harassment", "default_priority": "critical", "resolution_hours": 1, "escalate_to_role": "warden"},
    {"category": "safety", "default_priority": "critical", "resolution_hours": 1, "escalate_to_role": "warden"},
]

with open("data/sla_policies.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=sla_policies[0].keys())
    writer.writeheader()
    writer.writerows(sla_policies)

# 2. Students (20 synthetic hostel students)
blocks = ["Block A", "Block B", "Block C"]
students = []
for i in range(1, 21):
    students.append({
        "id": f"STU-{100 + i}",
        "name": fake.name(),
        "whatsapp_number": f"+91{random.randint(7000000000, 9999999999)}",
        "hostel_block": random.choice(blocks),
        "room_number": str(random.randint(101, 420)),
        "parent_contact": f"+91{random.randint(7000000000, 9999999999)}",
    })

with open("data/students.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=students[0].keys())
    writer.writeheader()
    writer.writerows(students)

# 3. Staff (6 maintenance staff + wardens)
roles = ["plumber", "electrician", "wifi_tech", "mess_supervisor", "warden", "warden"]
staff = []
for i, role in enumerate(roles, start=1):
    staff.append({
        "id": f"STF-{i:02d}",
        "name": fake.name(),
        "role": role,
        "assigned_block": "All" if role in ["wifi_tech", "warden"] else random.choice(blocks),
        "phone": f"+91{random.randint(7000000000, 9999999999)}",
        "active": True,
    })

with open("data/staff.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=staff[0].keys())
    writer.writeheader()
    writer.writerows(staff)

# 4. Complaints (25 realistic hostel complaints)
message_templates = {
    "water": [
        "No water supply in bathroom since 6 AM.",
        "Tap is leaking continuously in our room washroom.",
        "Hot water geyser is not working on 2nd floor.",
    ],
    "electricity": [
        "Fan regulator stopped working and sparks came out.",
        "Frequent power trip in our corridor.",
        "Tube light flickering badly in room.",
    ],
    "wifi": [
        "Wi-Fi keeps disconnecting every 5 minutes during classes.",
        "No internet connectivity in the 3rd floor wing.",
        "Very slow speed in hostel Wi-Fi since yesterday.",
    ],
    "food": [
        "Dal served at dinner was undercooked and cold.",
        "Drinking water cooler near mess smells bad.",
        "Insufficient breakfast quantity for late-batch students.",
    ],
    "safety": [
        "Main gate lock is broken, anyone can enter at night.",
        "Corridor lights are completely out near the staircase.",
    ],
    "ragging": [
        "Senior students are harassing freshers near Block A gate.",
    ],
    "harassment": [
        "Someone is repeatedly knocking on our room door late at night.",
    ],
}

role_for_category = {
    "water": "plumber",
    "electricity": "electrician",
    "wifi": "wifi_tech",
    "food": "mess_supervisor",
    "safety": "warden",
    "ragging": "warden",
    "harassment": "warden",
}

complaints = []
escalation_logs = []
base_time = datetime(2026, 12, 16, 8, 0)
log_counter = 1

for i in range(1, 26):
    cat = random.choices(
        list(message_templates.keys()),
        weights=[25, 25, 20, 15, 5, 5, 5],
        k=1
    )[0]
    student = random.choice(students)
    policy = next(p for p in sla_policies if p["category"] == cat)
    is_sensitive = cat in ["safety", "ragging", "harassment"]
    target_role = role_for_category[cat]
    assigned = next(s for s in staff if s["role"] == target_role)
    created = base_time + timedelta(hours=random.randint(0, 36))
    due = created + timedelta(hours=policy["resolution_hours"])

    if is_sensitive:
        status = "awaiting_warden_approval"
    else:
        status = random.choice(["open", "assigned", "in_progress", "resolved", "escalated"])

    tkt_id = f"TKT-2026-{i:03d}"
    complaints.append({
        "id": tkt_id,
        "student_id": student["id"],
        "raw_message": random.choice(message_templates[cat]),
        "category": cat,
        "priority": policy["default_priority"],
        "status": status,
        "assigned_staff_id": assigned["id"],
        "requires_human_approval": is_sensitive,
        "created_at": created.strftime("%Y-%m-%d %H:%M"),
        "sla_due_at": due.strftime("%Y-%m-%d %H:%M"),
    })

    if is_sensitive or status == "escalated":
        warden = next(s for s in staff if s["role"] == "warden")
        escalation_logs.append({
            "id": f"LOG-{log_counter:03d}",
            "ticket_id": tkt_id,
            "event_type": "warden_approval_requested" if is_sensitive else "sla_breach",
            "notified_staff_id": warden["id"],
            "notes": (
                f"Flagged as {cat}; held for human warden handling."
                if is_sensitive
                else f"SLA breach ({policy['resolution_hours']}h) for {cat}; escalated to warden."
            ),
            "timestamp": (created + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M"),
        })
        log_counter += 1

with open("data/complaints.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=complaints[0].keys())
    writer.writeheader()
    writer.writerows(complaints)

with open("data/escalation_logs.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=escalation_logs[0].keys())
    writer.writeheader()
    writer.writerows(escalation_logs)

print("Generated 5 CSV files in /data successfully!")