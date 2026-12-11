# Low-Level Design: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 1.0 (MVP)

## 1. Modules

| Module | Function | Input | Output |
|---|---|---|---|
| `core/nodes.py` | `safety_router(state)` | raw_text | in_scope, refer_out_reason |
| `core/nodes.py` | `intake(state)` | raw_text + answers | facts dict, language |
| `core/nodes.py` | `triage(state)` | text + facts | category, company, severity, confidence |
| `core/nodes.py` | `completeness_check(state)` | facts, category | missing_fields |
| `core/nodes.py` | `clarifier(state)` | missing_fields | interrupt question; resume par answer, rounds+1 |
| `core/nodes.py` | `authority_router(state)` | category, prior attempt | level, authority, ladder |
| `core/nodes.py` | `drafter(state)` | facts, authority, tone | draft, draft_method, summary |
| `core/nodes.py` | `critic(state)` | draft, facts | critic_passed, issues, revision_count |
| `core/nodes.py` | `action_planner(state)` | category, level, ladder | action_plan, evidence_checklist |
| `core/kb.py` | `authority_for(category, level)` | category, level | KB entry ya None |
| `core/llm.py` | `polish_letter(letter, facts)` | letter, facts | polished text ya None (fallback) |
| `core/db.py` | `save_case(state)` | final state | case_id |
| `core/db.py` | `escalate_case(case_id)` | case_id | updated case |
| `core/report.py` | `build_report(state)` | final state | Markdown pack |

Har node return mein sirf apni updated fields aur ek trace entry deta hai.
Trace entry: `{node, decision, latency_ms}`.

## 2. State schema (summary)

`ComplaintState` (`core/state.py`): input (raw_text, tone, language),
safety (in_scope, refer_out_reason), facts, category, severity,
confidence, missing_fields, clarification_rounds/answers, prior_attempt,
escalation_level, authority, escalation_ladder, draft, draft_method,
critic_passed/issues, revision_count, needs_review, action_plan,
evidence_checklist, aur `trace` jis par `operator.add` reducer hai.

## 3. Sequence (happy path)

```text
UI -> graph.invoke(initial_state, thread_id)
  safety_router -> intake -> triage -> completeness_check
    -> [missing?] clarifier --interrupt--> UI sawal -> Command(resume)
       -> intake -> triage -> completeness_check (loop, max 2)
    -> authority_router -> drafter -> critic
       -> [issues?] drafter -> critic (loop, max 2 revisions)
    -> action_planner -> END
UI result dikhata hai; save par db.save_case(state)
```

## 4. Conditional edge logic

- `_after_safety`: in_scope ? intake : refer_out
- `_after_completeness`: missing_fields aur rounds < 2 ? clarifier : authority_router
- `_after_critic`: passed ? planner : (revisions < 2 ? drafter : planner)

## 5. Fact extraction rules (Intake)

Regex-based, deterministic: amount (`Rs 28500`), units (`340 units`),
duration/date (`2 mahine se`, month name, `dd/mm/yyyy`), reference number,
account/consumer number (masked last 4), prior attempt yes/no phrases
Roman Urdu + English dono.

## 6. Classification rules (Triage)

Har category ke keyword list par score; sab se zyada score wali category.
Company hints list se naam match. Severity: disconnection/fraud/block ya
amount >= 50000 par high; amount >= 5000 ya repeated/long duration par
medium; warna low. Confidence = winning score / total score.

## 7. Critic rules

- Subject line maujood ho.
- Company ka naam letter mein ho (agar facts mein hai).
- Amount facts wala hi ho; letter mein koi aur rakam invented na ho.
- Threat language na ho.
- Clear request sentence ho.
Fail honay par issues list Drafter ko wapas jati hai; revision mein
threat words remove hote hain aur template dobara banta hai.

## 8. Error handling

- LLM exception/timeout: `polish_letter` None deta hai, template rehta hai.
- Clarification jawab bekaar ho: rounds counter loop rok deta hai.
- Critic limit: `needs_review=True`, UI warning dikhata hai.
- DB: har operation apna connection kholta hai, schema `CREATE TABLE
  IF NOT EXISTS` se idempotent hai.

## 9. Testing map

| Test | Kya verify hota hai |
|---|---|
| test_in_scope_complete_electricity_escalates | level 2 routing, NEPRA, critic pass, trace |
| test_missing_info_clarification_loop | interrupt, resume, company fill |
| test_clarification_loop_limit | 2 rounds par loop rukta hai, draft banta hai |
| test_out_of_scope_referred | property/court case refer out |
| test_threat_language_referred | threat par refer out |
| test_critic_catches_invented_amount | invented rakam pakri jati hai |
| test_critic_loop_limit_routing | revision routing dono taraf |
| test_banking_first_forum_and_45_day_note | level 1 + official 45-day note |
| test_save_list_get_escalate | SQLite poora cycle |

## 10. Presentation helpers

| Module | Function | Purpose |
|---|---|---|
| `core/presentation.py` | `completeness_for(facts)` | Deterministic tracked-field count |
| `core/presentation.py` | `fact_rows(state)` | Fact label, value aur source tag |
| `core/presentation.py` | `regenerate_case(state, edited_facts, tone)` | Edited facts se authority, letter, critic aur plan regenerate |
| `core/presentation.py` | `build_ics(state, start)` | Day 7 aur Day 15 personal follow-up reminders |
| `core/presentation.py` | `build_printable_html(state)` | Printable case report |
| `core/presentation.py` | `mermaid_diagram(graph)` | Generated Mermaid, fallback hand-maintained diagram |
| `core/evaluation.py` | `run_evaluation()` | Actual 30-case evaluation summary for CLI/dashboard |

Trace schema ab `node`, `input_summary`, `decision`, `output_summary`, `edge` aur `latency_ms` rakhta hai. State mein `fact_sources`, `completeness`, `severity_reason`, `authority_reason`, `draft_urdu` aur `followup_dates` add hain.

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


## v5 addendum: guide module

`core/guide.py` exposes `WELCOME`, `QUICK_REPLIES`, and
`answer_guide(question)`. Ordered regex intents route questions about
starting, category, required information, escalation levels, privacy,
LLM/fallback mode, download/share, no-reply handling, demo tips, safety,
greetings, and thanks. Unknown questions receive a bounded fallback that
lists supported topics. `app.py: render_guide(location, compact)` renders
home and sidebar variants with unique widget keys and shared session
history. `core/theme.py: guide_mascot_html()` returns the inline SVG
mascot.


## v5 language, typography, and layout addendum

Roman Urdu / English / Urdu UI toggle is stored in session state. It covers
hero, guide chatbot and quick replies, sidebar navigation, examples,
complaint form, and page headings; some deep result/evaluation labels remain
Roman Urdu/English mix. English uses Inter with Bricolage Grotesque display
headings. Urdu uses Noto Nastaliq Urdu 400/600/700, matching the local
Pakistan AQI app v11 font family/loading approach, with RTL blocks and
generous line-height. Layout uses a wide `min(1720px, 97vw)` content area,
330-380px designed sidebar, clamp-based responsive type/spacing, wrapping
controls, and no fixed-height content areas that would clip at browser zoom.

## v6 update
Spacious beige/navy/blue/magenta UI, simplified home page, side-button Saathi Guide with natural free-text answers (deterministic intents plus PII-masked Groq help for unmatched questions when a key is present), Fraunces/Inter/Noto Nastaliq Urdu typography. Core LangGraph workflow, 5 categories, 3 levels, PII masking, evaluation and exports unchanged.

## v7 changes (11 Dec 2026): dark premium projector UI

Full dark UI applied: background `#06110D`, card `#12291F`, text `#F2F8F5`, secondary `#C3D6CC`, emerald `#2EE6A8` for primary/done, amber `#FFB84D` for active/attention, coral `#FF7A7A` for errors. Blue-purple-magenta gradient, cartoon mascot, sparkles and colourful emoji icons removed. Compact hero, complaint box immediately below it, Demo mode as primary CTA, Saathi Guide top-right and in sidebar, supported categories as one line, examples in one even row. Inter is used for headings/body; Noto Naskh Arabic for readable Urdu UI text; Gulzar with Noto Nastaliq Urdu fallback for the Urdu letter, line-height 2.35 and large size. Letter paper is `#EFEBDD`; escalation active station is amber. Copy no longer implies the app sends/submits complaints. Fonts load from Google Fonts with system fallbacks, so load/cache once before an offline demo.

## v8 changes (11 Dec 2026): navy ink on warm cream

Palette replaced across theme, diagram, pipeline, mode badge and `.streamlit/config.toml`: page `#F4EFE6`, white cards with 2px `#CFC4B0` borders and shadow, text `#14213D`, secondary `#4A5675`, navy primary `#1B2A5C`, magenta accent `#B5176B` only for the active step or one main CTA per screen, success `#1F7A4D` only for ticks/small labels, error `#B3261E` with text, letter paper `#FFFDF8`. Solid navy hero and sidebar with cream text; rail motif is navy done, magenta active, empty pending. Green removed from UI code and config.

Typography is one UI family, Plus Jakarta Sans, at projector sizes: body 22px, buttons/chips 20px, captions minimum 18px, section headings 34-40px, hero 56-64px, button height about 60px. Urdu UI uses Noto Naskh Arabic; Urdu letter uses Gulzar/Noto Nastaliq at 30px with line-height 2.2 RTL. Fonts load from Google Fonts with system fallbacks, so open once online before an offline demo.

Home first screen is reduced to mode/PII badges, small Help button, compact navy hero, large complaint box with placeholder, one magenta “Shikayat tayyar karo” CTA, secondary outline Demo, supported-categories line and one even example row. Sidebar contains only four navigation buttons, a small RU/EN/Urdu language pill, mode badge and disclaimer; active navigation is correct and Guide highlights no menu item. Guide is a wide chat with greeting bubble, equal-height quick replies, large input and Ask button in one row, consistent language, masking and legal disclaimer. Pipeline rows are large with navy ticks and one magenta active step; letter paper, escalation ladder, Agent Trace conditional cards, evaluation metrics and How It Works diagram use the same tokens. Copy never claims the app sends or submits a complaint; verified-source claims appear only where the KB has `verified_on`, and ecommerce guidance stays labelled unverified where applicable.
