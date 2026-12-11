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
| raw_text | TEXT | PII-masked shikayat text |
| language | TEXT | roman_urdu / english / mixed |
| category | TEXT | electricity / gas / telecom / banking / ecommerce |
| company | TEXT | triage se mili company, nullable |
| severity | TEXT | low / medium / high |
| status | TEXT | Draft ready / Submitted / Waiting for reply / Escalated / Resolved |
| escalation_level | INTEGER | 1 = support, 2 = formal written, 3 = regulator/consumer body |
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

## v4 changes (11 Dec 2026): 5 categories, 3 levels, rules module

Scope ab **electricity, gas, telecom/internet, banking,
online shopping/courier** hai. Escalation levels teen hain:
**Level 1** informal/helpline/company support, **Level 2** formal
written company complaint, **Level 3** regulator/consumer body.
Prior informal attempt unresolved ho to Level 2, prior formal written
complaint unresolved ho to Level 3 select hota hai
(`core/rules.py: decide_level`).

Deterministic rules ab `core/rules.py` mein hain: required fields,
completeness field-count, routing helpers, loop limits
(clarify max 2, critic revisions max 2), ungrounded-number grounding,
threat-language detection aur critic issue checks. Nodes aur graph
routing yahi module use karte hain; `tests/test_rules.py` inhein cover
karta hai.

Authority KB ab 5 categories x 3 levels hai (`data/authorities.json`,
kb_version 2.0). Electricity/telecom/banking ke verified entries
official sources ke sath barqarar hain. Gas: SSGC/SNGPL helpline 1199
official pages se, formal written company complaint, phir OGRA
(official complaint form ke mutabiq licensee ko complaint ke 90 din
ke andar, supporting documents ke sath). Ecommerce seller/platform
Level 1-2 general guidance hain aur **unverified** labelled hain
(koi ek official source sab sellers ko cover nahi karta); Level 3
provincial Consumer Protection Council/District Consumer Court hai,
Punjab official page example ke tor par checked hai, lekin har
province ka body/procedure alag hai, pehle apni province confirm karein.

Exports asal mein ye hain: English letter .txt, Urdu letter .txt,
complaint pack .md, printable report .html, calendar .ics, WhatsApp
share link. DOCX/PDF export implemented nahi hai. LLM provider Groq
hai, default model `llama-3.3-70b-versatile` (`GROQ_MODEL` se badal
sakta hai), sirf Drafter letter polish ke liye, PII masking ke baad;
key na ho ya API fail ho to template fallback badge ke sath chalta hai.
LLM live test key ke baghair nahi hua.

Hard evaluation (40 self-authored cases, independent benchmark nahi),
11 Dec 2026 template mode: scope accuracy 95.0% (P 1.00 / R 0.93),
category 90.0%, level 93.3%, 3 failures (H15 mixed category,
H20 threat-language design decision, H31 no-obvious-keyword).
Keyword baseline: scope 85%, category 83.3%, level 80%, 9 failures.
Easy 30-case self-labeled set: category 25/25, scope 30/30,
level 25/25, sirf sanity check hai.

### v4 schema note
`db/schema.sql` asal implemented schema hai (cases, drafts,
agent_traces, escalation_events + indexes) aur `core/db.py` SCHEMA se
match karta hai; test isay verify karta hai. Draft pack ki tables
(case_facts, clarifications, authorities, eval_runs,
eval_case_results) **planned only** hain, implemented nahi: facts aur
clarifications graph/session state mein hain, authorities
`data/authorities.json` mein hain, evaluation results
`eval/results/` files mein hain. Saved case ka `raw_text` ab
PII-masked store hota hai; placeholder mapping kabhi persist nahi hoti.
Escalation level ab 1-3 hai, My Cases escalate Level 3 tak jata hai.


## v5 addendum: guide data

Saathi Guide adds no database table. Guide messages live only in Streamlit
session state for the current browser session and are cleared by the
clear-chat button or session end. No guide question is written to SQLite,
logs, or the LangGraph checkpointer by the application code.

## v6 update
Spacious beige/navy/blue/magenta UI, simplified home page, side-button Saathi Guide with natural free-text answers (deterministic intents plus PII-masked Groq help for unmatched questions when a key is present), Fraunces/Inter/Noto Nastaliq Urdu typography. Core LangGraph workflow, 5 categories, 3 levels, PII masking, evaluation and exports unchanged.

## v7 changes (11 Dec 2026): dark premium projector UI

Full dark UI applied: background `#06110D`, card `#12291F`, text `#F2F8F5`, secondary `#C3D6CC`, emerald `#2EE6A8` for primary/done, amber `#FFB84D` for active/attention, coral `#FF7A7A` for errors. Blue-purple-magenta gradient, cartoon mascot, sparkles and colourful emoji icons removed. Compact hero, complaint box immediately below it, Demo mode as primary CTA, Saathi Guide top-right and in sidebar, supported categories as one line, examples in one even row. Inter is used for headings/body; Noto Naskh Arabic for readable Urdu UI text; Gulzar with Noto Nastaliq Urdu fallback for the Urdu letter, line-height 2.35 and large size. Letter paper is `#EFEBDD`; escalation active station is amber. Copy no longer implies the app sends/submits complaints. Fonts load from Google Fonts with system fallbacks, so load/cache once before an offline demo.

## v8 changes (11 Dec 2026): navy ink on warm cream

Palette replaced across theme, diagram, pipeline, mode badge and `.streamlit/config.toml`: page `#F4EFE6`, white cards with 2px `#CFC4B0` borders and shadow, text `#14213D`, secondary `#4A5675`, navy primary `#1B2A5C`, magenta accent `#B5176B` only for the active step or one main CTA per screen, success `#1F7A4D` only for ticks/small labels, error `#B3261E` with text, letter paper `#FFFDF8`. Solid navy hero and sidebar with cream text; rail motif is navy done, magenta active, empty pending. Green removed from UI code and config.

Typography is one UI family, Plus Jakarta Sans, at projector sizes: body 22px, buttons/chips 20px, captions minimum 18px, section headings 34-40px, hero 56-64px, button height about 60px. Urdu UI uses Noto Naskh Arabic; Urdu letter uses Gulzar/Noto Nastaliq at 30px with line-height 2.2 RTL. Fonts load from Google Fonts with system fallbacks, so open once online before an offline demo.

Home first screen is reduced to mode/PII badges, small Help button, compact navy hero, large complaint box with placeholder, one magenta “Shikayat tayyar karo” CTA, secondary outline Demo, supported-categories line and one even example row. Sidebar contains only four navigation buttons, a small RU/EN/Urdu language pill, mode badge and disclaimer; active navigation is correct and Guide highlights no menu item. Guide is a wide chat with greeting bubble, equal-height quick replies, large input and Ask button in one row, consistent language, masking and legal disclaimer. Pipeline rows are large with navy ticks and one magenta active step; letter paper, escalation ladder, Agent Trace conditional cards, evaluation metrics and How It Works diagram use the same tokens. Copy never claims the app sends or submits a complaint; verified-source claims appear only where the KB has `verified_on`, and ecommerce guidance stays labelled unverified where applicable.

## v9 changes (11 Dec 2026): FINAL UI FREEZE

UI design is now frozen; after v9 only bug fixes, no new design ideas.
Cream/navy/magenta palette is unchanged. Projector sizes actually render
large (verified by computed-style screenshot QA at 1536x864 and a 125%
zoom equivalent): body 22px, complaint label 27px, hero title 64px,
section headings 34-40px, buttons/chips 20-22px, captions at least 18px,
magenta CTA 22px text at 64px height, complaint textbox 190px tall with
22px text and a readable `#3F4A6B` placeholder/privacy line.

Home order is fixed: navy hero, large complaint textbox, magenta
"Shikayat tayyar karo" CTA + Demo, polite/firm segmented pill buttons
(56px), heading "Aap in masalon par shikayat likh sakte hain", five white
category cards below the textbox (2px navy border, navy line SVG icons,
28px names, 20px examples, Company/Operator/Bank/Seller to regulator path
lines; clicking fills the textbox with that category example; selected
card gets the one magenta border), example chips, then the 5-step strip
(Shikayat likhein, Agents samjhein, Sawal ka jawab, Letter tayyar,
Escalation plan) as footer. No gradient cards. Sidebar menu items are all
left-aligned in one button style with a lighter active highlight, the
duplicate LLM badge was removed from the sidebar (one visible badge stays
on the home top row), language buttons are at least 48px, and the
disclaimer also appears as a small line in the main footer. Hero rail
active label is magenta-pink; inactive labels stay cream at 78% opacity.

Graph wording is consistent everywhere: **9 working nodes + 1 terminal
`refer_out` node**. The Clarifier edge is `clarifier -> intake`: the
user's answer is appended to the clarification answers and Intake/Triage
re-extract facts. Escalation level means **the next step to take**:
Level 1 helpline/support, Level 2 formal written company complaint,
Level 3 regulator/consumer body. Verified-source claims appear only
where the KB entry has `source_url` and `verified_on`; ecommerce
Level 1-2 remain labelled unverified guidance. `docs/Testing_Plan.md`
was added and `docs/LLD.md` completed against the actual code.

