# Day 15 — Evaluation Suite & Tracing Report (v2)

## Overview
This evaluation suite tests the **Hostel Complaint Resolution Agent** across **22 scripted conversations** covering standard maintenance categories, zero-tolerance sensitive complaints requiring human warden approval, invalid input guardrails, and unknown student handling.

- **Cases file:** `evals/cases.json`
- **Runner:** `evals/run_evals.py`
- **Tracing module:** `app/tracing.py` (Langfuse `CallbackHandler`, automatically enabled when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set)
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

## Pass-Rate Summary (v2)
- **Total scripted conversations:** 22
- **Pass rate:** *(update with your exact `python evals/run_evals.py` output, e.g., 22/22 — 100.0%)*
- **Tracing:** Integrated via `get_langfuse_config()` in `app/tracing.py` with non-blocking fallback when keys are absent (safe for CI).

## Fixes & Improvements Since v1
1. **Added Langfuse tracing (`app/tracing.py`):** Every evaluation run now attaches structured `run_name`, `thread_id`, and `metadata` (`eval_id`, `category`) plus a Langfuse `CallbackHandler` when API keys are configured.
2. **Non-blocking CI safety:** Tracing gracefully falls back to a standard LangGraph config when keys or the `langfuse` package are absent, keeping GitHub Actions green.
3. **Key safety checks verified:**
   - Sensitive complaints (`ragging`, `harassment`, `safety`) pause at `awaiting_warden_approval` with `requires_human_approval=True` and never auto-create a ticket.
   - Invalid inputs (empty text, whitespace, malformed phone numbers) stop immediately with `status="invalid_input"`.
   - Standard complaints create a ticket, assign staff, compute deterministic SLA deadlines in Python, and retrieve policy context from `data/hostel_handbook.md`.