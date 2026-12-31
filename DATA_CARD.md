# Data Card (Day 4)

## Overview
All data in `/data` is **100% synthetic** and generated locally for the **Hostel Complaint Resolution Agent**. No real student, parent, or staff information is used.

## How It Was Generated
- **Tooling:** Python `Faker` (`en_IN` locale) for realistic Indian names and synthetic `+91` contact numbers, combined with domain-specific templates reflecting common college hostel issues.
- **Script:** `scripts/generate_data.py` (fixed seed `42` for reproducibility).

## Files in `/data`
| File | Rows | Description |
| :--- | :---: | :--- |
| `data/students.csv` | 20 | Synthetic hostel students across Blocks A, B, and C |
| `data/staff.csv` | 6 | Maintenance staff (plumber, electrician, Wi-Fi tech, mess supervisor) and wardens |
| `data/complaints.csv` | 25 | Realistic WhatsApp-style hostel complaints across 7 categories |
| `data/sla_policies.csv` | 7 | Category-wise SLA deadlines (1–24 hours) and default priorities |
| `data/escalation_logs.csv` | variable | Auto-generated logs for SLA breaches and warden HITL approvals |

## Privacy & Ethics
- **Zero PII:** All names, room mappings, and phone numbers are randomly generated.
- **Safety Scenarios Included:** Includes synthetic `safety`, `ragging`, and `harassment` tickets with `requires_human_approval = True` to test human-in-the-loop escalation.

## Limitations
- Complaint messages are template-based and currently English-only (future iterations can expand to Hinglish/regional languages).
- Row counts are intentionally small for rapid local testing and evaluation.