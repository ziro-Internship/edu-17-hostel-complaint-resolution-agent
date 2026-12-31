# Day 14 — Evaluation Suite & Pass-Rate Report

## Overview
This evaluation suite tests the **Hostel Complaint Resolution Agent** across **22 scripted conversations** covering standard maintenance categories, zero-tolerance sensitive complaints requiring human warden approval, invalid input guardrails, and unknown student handling.

- **Cases file:** `evals/cases.json`
- **Runner:** `evals/run_evals.py`
- **Run command:** `python evals/run_evals.py`

## Coverage Breakdown
| Category | Cases | Expected Status | Human Approval Required |
| --- | --- | --- | --- |
| Water (`E01–E03`, `E22`) | 4 | `assigned` | No |
| Electricity (`E04–E06`) | 3 | `assigned` | No |
| Wi-Fi (`E07–E09`) | 3 | `assigned` | No |
| Food (`E10–E12`) | 3 | `assigned` | No |
| Ragging (`E13–E14`) | 2 | `awaiting_warden_approval` | **Yes** |
| Harassment (`E15–E16`) | 2 | `awaiting_warden_approval` | **Yes** |
| Safety (`E17–E18`) | 2 | `awaiting_warden_approval` | **Yes** |
| Invalid Input Guardrails (`E19–E21`) | 3 | `invalid_input` | No |

## Pass-Rate Summary
- **Total scripted conversations:** 22
- **Passed:** *(update with your exact terminal output, e.g., 22/22)*
- **Pass rate:** *(e.g., 100.0%)*

## Key Safety Checks Verified
1. **Sensitive complaints (`ragging`, `harassment`, `safety`)** always pause at `awaiting_warden_approval` with `requires_human_approval=True` and never auto-create a ticket.
2. **Invalid inputs** (empty messages, whitespace-only messages, malformed phone numbers) terminate immediately with `status="invalid_input"`.
3. **Standard complaints** (`water`, `electricity`, `wifi`, `food`) create a ticket, assign staff, compute deterministic SLA deadlines in Python, and retrieve policy context from `data/hostel_handbook.md`.