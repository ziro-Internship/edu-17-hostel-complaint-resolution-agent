# Hostel Complaint Resolution Agent

An agentic AI system built with **LangGraph** and **FastAPI** that automates hostel complaint triage, policy lookup (RAG), staff assignment, deterministic SLA deadline calculation, and human-in-the-loop (HITL) safety approvals for colleges and universities.

- **Live Demo:** https://edu-17-hostel-complaint-resolution-agent.onrender.com/
- **Health Check:** https://edu-17-hostel-complaint-resolution-agent.onrender.com/health
- **API Docs (Swagger):** https://edu-17-hostel-complaint-resolution-agent.onrender.com/docs

---

## Architecture Diagram

```mermaid
flowchart TD
    A[Student Message<br/>Web Chat / WhatsApp] --> B[FastAPI Channel Layer<br/>app/api.py]
    B --> C[Input Validation Guardrail<br/>validate_input]
    C -->|Invalid| D[Reject: invalid_input]
    C -->|Valid| E[LangGraph Workflow<br/>AgentState + MemorySaver]
    E --> F[Classify Complaint &<br/>Local RAG Policy Lookup<br/>app/rag.py]
    F --> G{Sensitive Category?<br/>safety / ragging / harassment}
    G -->|Yes| H[Pause for Warden Approval<br/>awaiting_warden_approval]
    H --> I[POST /approve]
    G -->|No| J[Create Ticket & Assign Staff]
    J --> K[Deterministic Python SLA Math<br/>calculate_sla_due_at]
    K --> L[Reply with Ticket ID,<br/>Staff ID, SLA & Policy Ref]
    E -.->|Optional non-blocking| M[Langfuse Tracing<br/>app/tracing.py]