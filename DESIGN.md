# Agent design (Day 5)

## Graph
```mermaid
flowchart TD
    START([Start: WhatsApp Message]) --> INGEST[identify_student]
    INGEST --> CLASSIFY[classify_complaint]
    CLASSIFY --> ROUTE{Is Sensitive?<br/>safety / ragging / harassment}

    ROUTE -- Yes --> HITL[approval: Warden Human-in-the-Loop]
    HITL --> APPROVE{approved?}
    APPROVE -- Yes --> LOG_ESCALATION[log_escalation]
    APPROVE -- No --> END([End])

    ROUTE -- No --> TICKET[create_ticket]
    TICKET --> ASSIGN[assign_staff]
    ASSIGN --> SLA_CHECK[check_sla]
    SLA_CHECK --> BREACHED{SLA Breached?}

    BREACHED -- Yes --> LOG_ESCALATION
    BREACHED -- No --> REPLY[send_whatsapp_reply]

    LOG_ESCALATION --> REPLY
    REPLY --> END