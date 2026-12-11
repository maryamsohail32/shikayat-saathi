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

## v3 changes (11 Dec 2026)

- LLM mode / fallback template badge home aur letter dono par; fallback
  wajah (`no_key` / `api_error`) state mein record hoti hai.
- PII masking (`core/privacy.py`) LLM call se pehle; mapping memory-only,
  database/logs/checkpointer mein kabhi save nahi hoti. Sirf masked count
  aur dropped placeholder names state/UI mein jate hain.
- Hard evaluation: 40 self-authored hard cases (`eval/hard_cases.jsonl`),
  real graph adapter (`eval/adapter.py`, clarifier auto-skip), keyword
  baseline, per-category metrics, confusion matrix, failure table with
  error analysis. Template results 11 Dec 2026: scope 95.0%
  (P 1.00 / R 0.89), category 84.2%, level 84.2%, 4 failures.
  Baseline: scope 88%, category 78.9%, level 68.4%, 9 failures.
  Cases self-authored hain, independent benchmark nahi.
- Safety router ab no-category-signal text (vague/gibberish) ko refer-out
  karta hai taake fake electricity letter na bane; gas/ecommerce/medical/
  politics/FIR phrases bhi out-of-scope hain. Prior-attempt aur unresolved
  phrase lists general Roman Urdu/English/Urdu-script signals se barhai
  gayin. Is ke baad bhi 4 failures bache, jo chhupaye nahi gaye.
- Rendered LangGraph diagram (`core/diagram.py`, st.graphviz_chart):
  node kinds asal code ke mutabiq hain, sirf Drafter LLM node hai.
  Raw Mermaid sirf expander mein hai.
- Dark-room projector theme (`core/theme.py`), clickable category cards,
  clarification chat bubbles + quick replies, critic revision diff
  (draft_versions + critic_history state mein), letter paper preview,
  authority source chip with verified date.
- GitHub Actions workflow (`.github/workflows/tests.yml`) unit tests aur
  hard eval chalata hai.
