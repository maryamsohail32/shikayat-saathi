# Low-Level Design: Shikayat Saathi


![Shikayat Saathi Low-Level Design diagram](diagrams/lld-agent-diagram.png)

*Class presentation LLD (har module ke bracket explanation ke sath): [lld-agent-diagram.html](diagrams/lld-agent-diagram.html). Animated version: [animated-hld-lld.html](diagrams/animated-hld-lld.html). Vector version: [lld-diagram.svg](diagrams/lld-diagram.svg).*

```mermaid
flowchart LR
    S[Safety Router] -->|in scope| I[Intake]
    S -->|out of scope| R[Refer Out]
    I --> T[Triage] --> C{Completeness}
    C -->|missing, max 2| CL[Clarifier]
    CL --> I
    C -->|complete| A[Authority Router]
    A --> D[Drafter] --> CR{Critic}
    CR -->|issues, max 2| D
    CR -->|passed / limit| P[Action Planner]
```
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

Typography is one UI family, Plus Jakarta Sans, at projector sizes: body 22px, buttons/chips 20px, captions minimum 18px, section headings 34-40px, hero 56-64px, button height about 60px. Urdu UI, guide, labels, buttons and Urdu letter use Noto Nastaliq Urdu 400/600/700 RTL with generous line-height (letter 30px, line-height 2.35). Fonts load from Google Fonts with system fallbacks, so open once online before an offline demo.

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
card gets the one magenta border), then the 5-step strip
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


## v9 LLD completion: module table with errors

Graph shape, stated the same in every document: **9 working nodes**
(`safety_router`, `intake`, `triage`, `completeness_check`, `clarifier`,
`authority_router`, `drafter`, `critic`, `action_planner`) **+ 1 terminal
`refer_out` node**. Wiring lives in `core/graph.py: build_graph()` with a
`MemorySaver` checkpointer by default, which is what makes the Clarifier
`interrupt()` pause/resume possible per `thread_id`.

| File | Function | Input | Output | Errors / failure behaviour |
|---|---|---|---|---|
| `core/nodes.py` | `safety_router(state)` | `raw_text` | `in_scope`, `refer_out_reason`, trace | Threat language, known out-of-scope topics, or no category signal return `in_scope=False`; never raises on odd text |
| `core/nodes.py` | `refer_out(state)` | `refer_out_reason` | trace only, then END | Terminal; no letter is produced |
| `core/nodes.py` | `intake(state)` | `raw_text` + `clarification_answers` | `facts`, `fact_sources`, `completeness`, `language`, trace | Regex extraction simply leaves fields absent when not found; missing fields are handled downstream, not by exception |
| `core/nodes.py` | `triage(state)` | text + facts | `category`, `confidence`, `severity`, `severity_reason`, updated `facts`/`fact_sources`/`completeness`, trace | No keyword winner keeps an earlier category or defaults to electricity; confidence is winning score / total score, a heuristic, not a calibrated probability |
| `core/nodes.py` | `completeness_check(state)` | `category`, `facts` | `missing_fields`, `completeness`, trace | Delegates to `core/rules.py: missing_fields()`; required fields are company, when_started, prior_attempt_known for every category |
| `core/nodes.py` | `clarifier(state)` | `missing_fields` | `interrupt({question, missing_fields})`; on resume `clarification_rounds+1`, `clarification_answers`, `pending_question`, trace | Pauses the graph; a useless answer still increments the round counter so the loop always terminates |
| `core/nodes.py` | `authority_router(state)` | `category`, facts prior attempt/kind, unresolved signals | `prior_attempt`, `escalation_level`, `authority`, `authority_reason`, `escalation_ladder`, trace | KB lookup via `core/kb.py`; ecommerce Level 1-2 entries carry `source_url: null` and are labelled unverified guidance in the UI |
| `core/nodes.py` | `drafter(state)` | facts, authority, tone, critic issues | `draft`, `draft_urdu`, `draft_method`, `llm_mode`, `llm_fallback_reason`, `pii_masked_count`, `pii_missing_tokens`, `draft_versions`, `summary_roman_urdu`, trace | Template letter is always built first; LLM polish failure keeps the template and records `no_key` / `api_error` / `empty_response` |
| `core/nodes.py` | `critic(state)` | `draft`, facts | `critic_passed`, `critic_issues`, `critic_history`, `revision_count`, `needs_review`, trace | Deterministic checks only (below); at the revision limit it sets `needs_review=True` instead of looping forever |
| `core/nodes.py` | `action_planner(state)` | category, level, authority, ladder | `action_plan`, `evidence_checklist`, `followup_dates`, trace | Follow-up dates are personal reminders (Day 7 / Day 15), never presented as official deadlines |
| `core/rules.py` | `decide_level(prior_kind, unresolved, explicit_level)` | prior attempt kind | Level 1, 2 or 3 | Capped at 3; level means the next step to take, not what already happened |
| `core/rules.py` | `route_after_safety` / `route_after_completeness` / `route_after_critic` | state | next node name | Pure functions, unit-tested without LangGraph |
| `core/rules.py` | `critic_issues(letter, facts, allowed_extra)` | letter + facts | issue list, empty means pass | See critic checks and limits below |
| `core/llm.py` | `polish_letter_detailed(letter, facts)` | template letter + facts | `{text, masked_count, missing_tokens, error}` | Single Groq attempt, 20s timeout, no retry loop; any exception returns `text=None, error="api_error"` and the exception text is never surfaced |
| `core/llm.py` | `guide_answer_llm(question, language)` | guide question | answer text or `None` | PII-masked before the call; `None` on no key/failure so the deterministic guide answers instead |
| `core/privacy.py` | `mask_pii(text)` / `unmask(text, mapping)` | raw text | masked text + in-memory mapping / restored text + dropped placeholder names | CNIC, phone, Luhn-valid card, IBAN and email become `[[TYPE_n]]` placeholders; OTP/PIN/CVV/password values are removed permanently |
| `core/kb.py` | `authority_for(category, level)`, `ladder_for(category)` | category, level | KB entry / 3-entry ladder | Reads `data/authorities.json` (kb_version 2.0, 5 categories x 3 levels) |
| `core/db.py` | `save_case`, `list_cases`, `get_case`, `escalate_case`, `update_status` | final state / case id | case id / rows | SQLite, schema created idempotently; saved `raw_text` is PII-masked, the mapping is never persisted |
| `core/guide.py` | `answer_guide_smart(question, language)` | free-text question | guide answer | Deterministic intents first; unmatched questions use PII-masked Groq help when a key exists, else a helpful bounded fallback. Never invents authority contacts or legal advice |
| `core/presentation.py` | `regenerate_case`, `build_ics`, `build_printable_html`, `whatsapp_share_url`, `mermaid_diagram` | result state | regenerated result / exports | Fact edits regenerate authority, letter, critic and plan without re-running the whole graph |
| `core/evaluation.py`, `eval/` | `run_evaluation()`, hard-eval adapter/baseline | labeled cases | metrics, confusion matrix, failures | Self-authored sets; results are a sanity/regression check, not an independent benchmark |

## v9 state schema: who writes which keys

`ComplaintState` is a `TypedDict` in `core/state.py`. `trace` uses an
`operator.add` reducer so every node appends its own entry
(`node`, `input_summary`, `decision`, `output_summary`, `edge`,
`latency_ms`) instead of overwriting.

| Node | State keys written |
|---|---|
| input (`initial_state`) | `case_id`, `raw_text`, `language`, `tone`, plus defaults for every other key |
| `safety_router` | `in_scope`, `refer_out_reason`, `trace` |
| `refer_out` | `trace` |
| `intake` | `facts`, `fact_sources`, `completeness`, `language`, `trace` |
| `triage` | `category`, `confidence`, `severity`, `severity_reason`, `facts` (company hint), `fact_sources`, `completeness`, `trace` |
| `completeness_check` | `missing_fields`, `completeness`, `trace` |
| `clarifier` | `clarification_rounds`, `clarification_answers`, `pending_question`, `trace` |
| `authority_router` | `prior_attempt`, `escalation_level`, `authority`, `authority_reason`, `escalation_ladder`, `trace` |
| `drafter` | `draft`, `draft_urdu`, `draft_method`, `llm_mode`, `llm_fallback_reason`, `pii_masked_count`, `pii_missing_tokens`, `draft_versions`, `summary_roman_urdu`, `trace` |
| `critic` | `critic_passed`, `critic_issues`, `critic_history`, `revision_count`, `needs_review`, `trace` |
| `action_planner` | `action_plan`, `evidence_checklist`, `followup_dates`, `trace` |

Facts inside `facts`: `issue_summary`, `amount_pkr`, `units`,
`when_started`, `reference_number`, `account_ref_masked` (last 4 digits
only), `prior_attempt_known`, `prior_attempt`, `prior_kind`
(`informal` / `formal` / `None`), and `company` (Intake preserves an
edited company; Triage fills it from company hints).

## v9 routing functions (actual names in `core/rules.py`)

- `route_after_safety(state)` returns `"intake"` when `in_scope` is true,
  else `"refer_out"`. Graph aliases it as `_after_safety`.
- `route_after_completeness(state)` returns `"authority_router"` when
  `missing_fields` is empty **or** `clarification_rounds >= 2`
  (`MAX_CLARIFICATION_ROUNDS`), else `"clarifier"`.
- The Clarifier edge is `clarifier -> intake` (a plain edge, not
  conditional): the resume answer is appended to
  `clarification_answers`, then Intake and Triage re-extract facts from
  raw text plus answers before Completeness Checker runs again.
- `route_after_critic(state)` returns `"action_planner"` when
  `critic_passed` is true **or** `revision_count >= 2`
  (`MAX_REVISIONS`), else `"drafter"` for a revision pass.
- `decide_level(prior_kind, unresolved, explicit_level=1)`: no prior
  attempt means Level 1 (helpline/support next); prior informal attempt
  unresolved means Level 2 (formal written company complaint next);
  prior formal written complaint unresolved means Level 3
  (regulator/consumer body next). Level is the next step to take.

## v9 critic checks and their limits

`core/rules.py: critic_issues()` is deterministic and checks exactly:
subject line present; company name present when facts have one; the fact
amount present unchanged; no ungrounded numbers (any number in the letter
that appears in no fact and was not system-supplied, PII placeholders
ignored); no threat language (Roman Urdu/English/Urdu-script patterns);
and a clear request word (request/kindly/please/resolve/refund/correct or
Urdu equivalent). Limits, honestly: it cannot judge tone quality, legal
correctness, or whether the issue summary itself is accurate; a letter
can pass the critic and still need human review, which is why the UI
shows the critic badge and a review warning at the revision limit.

## v9 LLM wrapper: output, retry, fallback

There is no structured-output mode and no retry loop, by design for
predictability. `polish_letter_detailed()` builds the deterministic
template first, masks PII, then makes one Groq chat completion
(default model `llama-3.3-70b-versatile`, `GROQ_MODEL` overrides,
temperature 0.2, 20s timeout) asking for clarity/politeness only with
facts and `[[PLACEHOLDER]]` tokens kept exact. Responses of 100
characters or less are rejected as `empty_response`. Any exception
returns `api_error`; no key returns `no_key`. In every failure case the
template letter is kept and the UI badge says fallback template mode
with the reason. The critic still checks whichever letter survives.

## v9 PII masking flow

Mask, then call, then unmask, all inside one function call:
`mask_pii(letter)` and `mask_pii(json.dumps(facts))` replace CNIC,
phone, Luhn-valid card, IBAN and email with `[[TYPE_n]]` placeholders
and permanently remove OTP/PIN/CVV/password values. Only masked text
leaves the machine. The mapping exists only in local memory for that
call; it is never written to state, database, logs, or the LangGraph
checkpointer. After the response, `unmask()` restores placeholders and
reports any placeholder names the LLM dropped (`pii_missing_tokens`),
which the UI warns about. Only the masked count reaches state/UI.
The Saathi Guide LLM path masks the question the same way.

## v9 sequence paths

Happy path: `safety_router -> intake -> triage -> completeness_check
-> authority_router -> drafter -> critic (pass) -> action_planner ->
END`, streamed to the UI with `stream_mode="updates"` so the live
pipeline shows each node and its result chip as it completes.

Clarify path: `completeness_check` finds missing fields,
`route_after_completeness` sends the graph to `clarifier`, which calls
`interrupt()`; the UI shows the question with quick replies, the user
answers, the UI resumes with `Command(resume=answer)` on the same
`thread_id`, and `clarifier -> intake` loops back for re-extraction.
Maximum 2 rounds; after that the graph proceeds with what it has.

Critic revision path: `drafter -> critic` finds issues,
`route_after_critic` returns `"drafter"`, the Drafter rebuilds the
letter (threat phrases stripped, template regenerated) and appends a
new `draft_versions` entry; the UI shows the v1 to v2 diff. Maximum 2
revisions; if issues remain, `needs_review=True` and the UI warns the
user to review before sending.

Refer-out path: `safety_router -> refer_out -> END` with a plain
reason; no letter, no fake routing.

## v9 error handling table

| Failure | Behaviour | User sees |
|---|---|---|
| No `GROQ_API_KEY` | Template letter, `llm_mode="fallback"`, reason `no_key` | "Fallback template mode" badge; app fully works |
| Groq API error/timeout | Template letter kept, reason `api_error`, exception text never shown | Fallback badge with reason |
| LLM returns empty/short text | Rejected as `empty_response`, template kept | Fallback badge with reason |
| LLM drops a PII placeholder | `pii_missing_tokens` recorded | Warning to re-add own details before sending |
| Vague/gibberish complaint | Safety Router refer-out, no category signal | Plain explanation, ask for category detail |
| Threat language | Safety Router refer-out | Safety explanation; no letter |
| Missing info after 2 clarifier rounds | Graph proceeds with available facts | Completeness meter shows missing fields |
| Critic issues after 2 revisions | `needs_review=True` | Review warning with the issue list |
| Ecommerce authority | Level 1-2 unverified guidance, Level 3 provincial body | "Unverified guidance" label; confirm province/seller channel |
| Database | Idempotent schema creation, per-operation connections | Cases persist in My Cases; saved text is PII-masked |

## v11 changes (11 Dec 2026): Urdu Nastaliq font bugfix

Bug fix only, UI otherwise frozen. All Urdu text now uses **Noto Nastaliq
Urdu 400/600/700** from Google Fonts: Urdu UI toggle, sidebar, labels,
buttons, category cards, Saathi Guide, Urdu summary/letter blocks and the
printable Urdu letter. Urdu remains RTL/right-aligned where appropriate,
with larger line-height and button/input/card padding so Nastaliq does not
clip. English/Roman UI typography is unchanged.

Home/result flow is straight and linear: left sidebar navigation stays;
the main column runs hero, complaint textbox, tone pills, magenta CTA +
Demo, then clarification/result letter directly below. Category/example
options live in a right-side panel beside the textbox as compact clickable
rows (icon, name, example, path); clicking fills the textbox without
scrolling down and back up. The 5-step strip is a footer and does not
interrupt the flow. Columns stack on narrow screens.

## v12 changes (11 Dec 2026): approved examples slider

Maryam approved the slider preview before implementation. The right-side
examples panel is now a clear slider instead of a long vertical list:
heading "Misaal choose karein", a short instruction, one category card
at a time, large circular previous/next arrows, dot/pill indicators and
a counter such as "1 / 5 - Bijli". The active card has the magenta
border and contains the navy line icon, large category name, example,
bold authority path and the "Ye misaal bharein" button inside the card.
Previous/next wrap around the five categories (Bijli, Gas, Telecom,
Banking, Online order); filling an example updates the main complaint
textbox and selected category without scrolling. The main flow remains
hero, textbox, tone pills, magenta CTA + Demo, then result/letter
directly below. Slider copy is language-aware in Roman Urdu, English
and Urdu Nastaliq.

## v13 changes (11 Dec 2026): voice complaint input

Module: `core/voice.py`. `transcribe_audio(audio_bytes, filename, language)` inputs raw bytes, original filename for extension validation, and UI language (`roman`/`en`/`ur`); outputs `{text, error, model}`. It rejects empty/unsupported/over-25MB audio before any API call, returns `no_key` without inventing a transcript, maps Groq exceptions to `api_error` without surfacing exception text, and returns `empty_transcript` for blank Whisper output. UI function `render_voice_input()` in `app.py` renders record/upload mode pills, `st.audio_input` or `st.file_uploader`, audio preview, transcribe button, localized notices, and privacy copy. On success it sets `st.session_state.complaint_text` before the textbox widget is created; it does not call `run_new_case`.

## v14 changes (11 Dec 2026): official source finder module

Module: `core/source_finder.py`. `is_verified_authority(authority)` requires `source_url`, `verified_on`, and a non-unverified status. `official_search_links(category, company, language)` returns curated official-domain query links and an optional company search link; labels never contain invented phone numbers or email addresses. `build_source_panel(result, language)` returns category, company/missing flag, authority, level, reason, channel, source/date/status, verified flag, localized note/steps, search links, and no-submission note. `email_draft_url(letter)` returns a recipient-free mailto URL. UI function `render_source_finder(result)` in `app.py` renders the panel and buttons; copy reveals a native copy-ready code block. Guide intent `send_where` answers where/how-to-send questions in Roman Urdu, English, and Urdu without inventing contacts.

## v15 changes (11 Dec 2026): typing/voice toggle

UI state: `input_mode` defaults to `write`. `render_input_toggle()` in `app.py` returns the mode and reruns on pill click. Write branch owns `complaint_text` widget, tone and CTA; voice branch owns `render_voice_input()`. Transcription success writes `complaint_text`, flips `input_mode` to `write`, sets `voice_notice`, and reruns; `render_voice_notice()` shows the success message above the textbox. Slider/demo callbacks flip to `write` before filling text.

## v16 visual diagrams (11 Dec 2026)

Polished projector-readable LLD image and animated HTML were added under `docs/diagrams/`. The diagram shows `app.py`, `core/voice.py`, `core/guide.py`, shared `ComplaintState`, trace reducer, `core/graph.py`, `core/nodes.py`, `core/rules.py`, `core/privacy.py`, `core/llm.py`, `core/source_finder.py`, `core/kb.py` and `core/db.py`, followed by the LangGraph flow with Safety, Clarifier and Critic conditional edges/loops.

## v17 changes (11 Dec 2026)

- Module-based LLD diagram: UI/Input, LangGraph Core aur Support Modules, har module ke neeche bracket explanation aur routing functions. Cream/navy/magenta design.
