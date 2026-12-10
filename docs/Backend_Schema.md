# Backend Schema: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 1.0 (MVP) | Database: SQLite

Database file `shikayat_saathi.db` app ke sath banti hai aur
`.gitignore` mein hai. Schema `core/db.py` mein defined hai.

## Tables

### cases

| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | auto-increment Case ID |
| created_at | TEXT | UTC ISO timestamp |
| raw_text | TEXT | user ki original shikayat |
| language | TEXT | roman_urdu / english / mixed |
| category | TEXT | electricity / telecom / banking |
| company | TEXT | triage se mili company, nullable |
| severity | TEXT | low / medium / high |
| status | TEXT | Draft ready / Submitted / Waiting for reply / Escalated / Resolved |
| escalation_level | INTEGER | 1 = company, 2 = regulator/forum |
| authority_name | TEXT | current level ki authority |
| summary | TEXT | Roman Urdu summary |

### drafts

| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| case_id | INTEGER FK -> cases.id | |
| version | INTEGER | draft version |
| method | TEXT | template / groq-llm-polished |
| body | TEXT | letter text |
| critic_passed | INTEGER | 1/0 |
| created_at | TEXT | UTC ISO timestamp |

### agent_traces

| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| case_id | INTEGER FK -> cases.id | |
| node_name | TEXT | agent ka naam |
| decision | TEXT | agent ka decision summary |
| latency_ms | REAL | node ka time |

### escalation_events

| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| case_id | INTEGER FK -> cases.id | |
| from_level | INTEGER | |
| to_level | INTEGER | |
| reason | TEXT | escalation ki wajah |
| created_at | TEXT | UTC ISO timestamp |

## Knowledge base (file, table nahi)

`data/authorities.json` mein authority entries hain: category, level,
name, channel, source_url, verified_on, verification_status. Ye file
repo mein jati hai taake har claim ka source audit ho sakay.

## LangGraph checkpointer

Graph ki pause/resume state MemorySaver checkpointer rakhta hai
(in-memory, thread_id ke sath). Ye SQLite schema ka hissa nahi hai;
app restart honay par adhoora clarification session khatam ho jata hai,
lekin saved cases database mein mehfooz rehte hain.

## Privacy notes

- Account/consumer number database mein save nahi hota; state mein sirf
  masked last-4 rehta hai aur letter mein bhi wahi jata hai.
- API key database ya files mein kabhi save nahi hoti.

## Presentation-only state

Database schema change nahi hua. `fact_sources`, `completeness`, `severity_reason`, `authority_reason`, `draft_urdu` aur `followup_dates` LangGraph/session state mein hain. Saved case mein existing cases, drafts, agent_traces aur escalation_events tables use hoti hain.
