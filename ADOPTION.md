# Client Adoption Kit — Hostel Complaint Resolution Agent

This guide explains how any college or university can adopt the **Hostel Complaint Resolution Agent** in under 10 minutes without modifying core Python code.

## 1. Configuration File (`config/client.yaml`)
All institution-specific settings live in `config/client.yaml`:
- **Client Identity:** `client.id`, `client.name`, `client.support_email`, `client.timezone`
- **Channels:** `whatsapp_enabled`, `web_chat_enabled`, `default_country_code`
- **SLA Windows (`sla_hours`):** Per-category resolution deadlines in hours
- **Guardrails (`human_approval_categories`):** Categories that always pause for warden approval (`safety`, `ragging`, `harassment`)
- **Staff Roster (`staff_roster`):** Default staff/warden IDs assigned per complaint category

## 2. How to Onboard a New University (Swap Procedure)
1. Copy `config/client.yaml` (or use `config/client_second_demo.yaml` as a template).
2. Update the institution name, support email, SLA hours, and staff roster IDs.
3. Replace `data/hostel_handbook.md` with the new university's hostel rules and escalation policies.
4. Set environment variables (optional Langfuse tracing keys: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`).
5. Run the automated verification suite:
   ```bash
   pytest -v
   python evals/run_evals.py