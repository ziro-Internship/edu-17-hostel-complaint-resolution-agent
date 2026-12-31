# Data schema (Day 3)

All data is synthetic. No real people.

## Tables

### students
| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | STU-101 | Primary key |
| name | text | Rahul Verma | fake |
| whatsapp_number | text | +919876543210 | fake |
| hostel_block | text | Block A | |
| room_number | text | 204 | |
| parent_contact | text | +919811122233 | fake |

### staff
| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | STF-01 | Primary key |
| name | text | Ramesh Kumar | fake |
| role | text | plumber | plumber, electrician, wifi_tech, mess_supervisor, warden |
| assigned_block | text | Block A | or All |
| phone | text | +919800011101 | fake |
| active | boolean | true | currently on duty |

### complaints
| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | TKT-2026-001 | Primary key |
| student_id | text | STU-101 | FK -> students.id |
| raw_message | text | No water in Block A bathroom | original WhatsApp text |
| category | text | water | water, electricity, food, wifi, safety, ragging, harassment |
| priority | text | high | low, medium, high, critical |
| status | text | assigned | open, awaiting_warden_approval, assigned, resolved, escalated |
| assigned_staff_id | text | STF-01 | FK -> staff.id |
| requires_human_approval | boolean | false | true for safety, ragging, harassment |
| created_at | text | 2026-12-16 08:30 | ISO timestamp |
| sla_due_at | text | 2026-12-16 14:30 | deadline based on SLA |

### sla_policies
| Field | Type | Example | Notes |
|---|---|---|---|
| category | text | water | Primary key |
| default_priority | text | high | |
| resolution_hours | integer | 6 | whole hours before SLA breach |
| escalate_to_role | text | warden | role alerted on delay |

### escalation_logs
| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | LOG-001 | Primary key |
| ticket_id | text | TKT-2026-003 | FK -> complaints.id |
| event_type | text | warden_approval_requested | sla_breach, warden_approval_requested, warden_approved |
| notified_staff_id | text | STF-04 | FK -> staff.id |
| notes | text | Flagged as ragging; held for warden. | short context |
| timestamp | text | 2026-12-16 10:01 | ISO timestamp |

## Sample rows

**complaints**
| id | student_id | raw_message | category | priority | status | assigned_staff_id | requires_human_approval | created_at | sla_due_at |
|---|---|---|---|---|---|---|---|---|---|
| TKT-2026-001 | STU-101 | No water in Block A 2nd floor bathroom since morning | water | high | assigned | STF-01 | false | 2026-12-16 08:30 | 2026-12-16 14:30 |
| TKT-2026-002 | STU-102 | Wi-Fi keeps disconnecting in room 312 | wifi | medium | open | STF-03 | false | 2026-12-16 09:15 | 2026-12-17 09:15 |
| TKT-2026-003 | STU-103 | Senior students are ragging juniors near Block A gate | ragging | critical | awaiting_warden_approval | STF-04 | true | 2026-12-16 10:00 | 2026-12-16 11:00 |

**escalation_logs**
| id | ticket_id | event_type | notified_staff_id | notes | timestamp |
|---|---|---|---|---|---|
| LOG-001 | TKT-2026-003 | warden_approval_requested | STF-04 | Flagged as ragging; held for human warden handling. | 2026-12-16 10:01 |
| LOG-002 | TKT-2026-001 | sla_breach | STF-04 | Water issue unresolved past 6-hour SLA; escalated to warden. | 2026-12-16 14:35 |

## How tables connect
- `complaints.student_id` -> `students.id`
- `complaints.assigned_staff_id` -> `staff.id`
- `complaints.category` -> `sla_policies.category`
- `escalation_logs.ticket_id` -> `complaints.id`
- `escalation_logs.notified_staff_id` -> `staff.id`