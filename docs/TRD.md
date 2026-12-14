# Technical Requirement Document: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 1.0 (MVP)

## 1. Architecture summary

Streamlit UI -> LangGraph workflow (9 working nodes + 1 terminal `refer_out` node, shared typed state) ->
tools (authority KB JSON, optional Groq LLM, report builder) ->
SQLite persistence. Detail `HLD.md` aur `LLD.md` mein hai.

## 2. Tech stack and justification

| Layer | Choice | Kyun |
|---|---|---|
| Language | Python 3.10+ | Course language, sab libraries available |
| Agent workflow | LangGraph | Conditional edges, loops, interrupt, checkpointer |
| UI | Streamlit | Tez demo, Python-only, course mein seekha |
| LLM (optional) | Groq API | Free tier, tez; sirf letter polish ke liye |
| Storage | SQLite | Zero setup, single-user demo ke liye kaafi |
| KB | JSON file | Har entry par source_url + verified_on, asaan audit |

## 3. LangGraph design

- State: `ComplaintState` TypedDict (`core/state.py`). `trace` field par
  `operator.add` reducer hai taake har node append kare, overwrite na ho.
- Nodes: safety_router, refer_out, intake, triage, completeness_check,
  clarifier, authority_router, drafter, critic, action_planner.
- Conditional edges:
  1. safety: in_scope -> intake, warna refer_out.
  2. completeness: missing info aur rounds < 2 -> clarifier, warna router.
  3. critic: pass -> planner; issues aur revisions < 2 -> drafter dobara.
- Human-in-the-loop: clarifier `interrupt()` se graph pause karta hai;
  user ka jawab `Command(resume=...)` se wapas jata hai. MemorySaver
  checkpointer thread state rakhta hai.
- Loop limits: `MAX_CLARIFICATION_ROUNDS = 2`, `MAX_REVISIONS = 2`.
  Limit ke baad workflow aage barhta hai aur `needs_review` flag lagta hai.

## 4. LLM integration

- Sirf Drafter letter polish karta hai, woh bhi tab jab `GROQ_API_KEY`
  environment mein ho. Prompt facts ko exact rakhne ki hidayat deta hai.
- Timeout 20s; koi bhi error ho to template letter use hota hai.
- Classification aur routing deterministic rules se hain taake evaluation
  repeatable ho aur bina key ke bhi poora system chale.
- Key kabhi log, print ya UI mein show nahi hoti.

## 5. Knowledge base design

`data/authorities.json`: har category ke liye level 1 (company) aur
level 2 (regulator/forum) entries. Har entry: name, channel description,
official `source_url`, `verified_on`, `verification_status`. Koi contact
detail, deadline ya legal claim official source ke baghair nahi. Banking
mein 45-day wording SBP Sunwai FAQ se li gayi hai aur source linked hai.

## 6. Data storage

SQLite tables: cases, drafts, agent_traces, escalation_events.
Schema detail `Backend_Schema.md` mein hai. Database file `.gitignore`
mein hai; repo mein sirf code aur KB jata hai.

## 7. Error handling and fallbacks

- LLM unavailable/fail: template letter, method trace mein record hota hai.
- User clarification ka jawab na de / "maloom nahi" likhe: 2 rounds ke
  baad workflow missing info ke sath aage barhta hai.
- Critic bar bar fail kare: 2 revisions ke baad letter `needs_review`
  warning ke sath dikhta hai.
- Out-of-scope input: refer-out message, koi letter nahi banta.

## 8. Security and privacy

- `.env` gitignored; `.env.example` mein sirf placeholder hai.
- Account/consumer number state mein sirf masked (last 4 digits) rehta hai.
- User ko disclaimer har jagah nazar ata hai: not legal advice, system
  complaint submit nahi karta.

## 9. Performance targets

- Template mode: poora graph run aam tor par 1 second se kam.
- LLM mode: ek extra API call, timeout 20s ke andar fallback.

## 10. Testing strategy

- Unit/graph tests (`tests/test_graph.py`): in-scope escalation path,
  clarification interrupt + resume, clarification loop limit,
  out-of-scope refer, threat language, critic invented-amount detection,
  critic loop-limit routing, banking first-forum + 45-day note.
- DB tests (`tests/test_db.py`): save, list, get, escalate, status update
  temporary database par.
- Evaluation (`eval/run_eval.py`): 30 self-labeled cases, category /
  scope / escalation-level accuracy aur average latency report hoti hai.
- Streamlit AppTest se app startup aur button flow verify kiya gaya.

Evaluation limitation: labels author ke khud likhe hue hain aur cases
rules ki vocabulary se milte julte hain, is liye high accuracy ko
benchmark na samjha jaye. Ye sirf regression/sanity check hai.

## 11. Deployment

Local run: `streamlit run app.py`. Streamlit Community Cloud par deploy
karna ho to GROQ_API_KEY wahan ke secrets mein rakhein, repo mein nahi.

## 12. Technical risks and mitigation

| Risk | Mitigation |
|---|---|
| KB purani ho jaye | verified_on date, official links, re-verify reminder |
| LLM fact badal de | critic check, template fallback, facts prompt mein exact |
| Roman Urdu spelling variations | keyword lists + clarification sawal |
| Infinite loop | hard counters dono loops par |

## 13. Streaming, presentation and evaluation architecture

- `app.py` LangGraph ko `stream_mode="updates"` se chalata hai. Har node update live stepper mein result chip aur latency ke sath render hota hai. Interrupt par stepper paused state dikhata hai; final state checkpointer snapshot se liya jata hai.
- Trace entries mein `input_summary`, `output_summary`, `decision`, `edge` aur `latency_ms` hain taake conditional edges aur loops viva mein explain ho saken.
- `core/presentation.py` deterministic helpers rakhta hai: completeness field-count, fact source rows, WhatsApp URL, ICS calendar, printable HTML, Mermaid diagram aur editable-facts regeneration.
- Editable facts regeneration poora graph dobara nahi chalata; Authority Router, Drafter, Critic aur Action Planner rerun hote hain aur trace mein User Edit entry add hoti hai.
- `core/evaluation.py` CLI aur Streamlit dashboard dono ke liye shared actual evaluation runner hai. 30 cases self-labeled hain, is liye results sanity/regression check hain, benchmark nahi.
- Urdu letter template-based hai aur RTL Noto Nastaliq Urdu mein render hota hai. Urdu PDF shaping scope mein nahi; Urdu text download aur printable HTML available hai.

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

### Decision log (v4)
| Decision | Reason |
|---|---|
| 5 categories, 3 levels | Maryam ki clarification; gas/ecommerce workflow implement kiya, authority honesty ke sath |
| Rules in core/rules.py | Deterministic logic ek jagah, unit-testable, graph/nodes share karte hain |
| Ecommerce L1/L2 unverified guidance | Koi ek official source sab sellers/platforms ko cover nahi karta |
| Provincial consumer body L3 | Consumer protection provincial hai; Punjab example checked, baqi confirm karein |
| Template fallback | Demo reliability; API fail ho to crash nahi |
| Masked raw_text storage | Saved case mein sensitive identifiers na rahen |


## v5 addendum: guide chatbot architecture

`core/guide.py` contains deterministic intent patterns, quick replies, and
Roman Urdu/English answers. It has no LangGraph, database, or LLM
dependency. Streamlit session state stores only the visible guide chat
history. Optional LLM enhancement was intentionally not used for the
guide, because deterministic answers are safer for instructions, privacy,
and authority-related questions. Unit tests cover quick replies, intent
routing, fallback, and absence of invented contacts.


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

`core/voice.py: transcribe_audio(audio_bytes, filename, language)` validates non-empty audio, supported extension (wav/mp3/m4a/ogg/webm), and 25 MB maximum before calling Groq Whisper. Model defaults to `whisper-large-v3` and can be overridden with `GROQ_WHISPER_MODEL`; the key comes only from `GROQ_API_KEY` in `.env` and is never logged/shown. Language hint is `ur` for Roman Urdu/Urdu UI and `en` for English UI. The UI uses `st.audio_input` for mic recording with file-upload fallback. Audio leaves the machine only on explicit transcribe click. Errors return stable codes (`no_key`, `api_error`, `empty_transcript`, `unsupported_format`, `too_large`, `empty_audio`) mapped to friendly localized messages. Transcript text fills `complaint_text` for review; LangGraph state and submission behaviour are unchanged.

## v14 changes (11 Dec 2026): official source finder implementation

`core/source_finder.py: build_source_panel(result, language)` is deterministic and display-only. It reads the existing Authority Router result and KB fields (`name`, `channel`, `source_url`, `verified_on`, `verification_status`), marks an entry verified only when source/date exist and status is not unverified, and returns localized send steps plus curated official-domain search links. `official_search_links()` builds Google query links restricted to curated regulator domains where applicable, plus a company official-complaint search link when a company fact exists. No HTTP request, scraping, API key, or LLM call is used. `email_draft_url()` creates a `mailto:` draft with subject/body only and no invented recipient. The Streamlit panel is rendered before the result tabs so the destination is prominent while the straight flow remains intact.

## v15 changes (11 Dec 2026): typing/voice toggle

`st.session_state.input_mode` (`write` default / `voice`) controls the home main column. `render_input_toggle()` renders language-aware large pills. Write mode renders textbox/privacy/tone/CTA/Demo; voice mode renders `render_voice_input()` only. Successful transcription sets `complaint_text`, sets `input_mode='write'`, stores a success notice and reruns so the textbox is shown for review. `_fill_category()` and `_load_sample()` also set `input_mode='write'` in callbacks before widgets instantiate.

## Final Capstone upgrade (14 Dec 2026): FastAPI backend

- `api/main.py`: FastAPI REST endpoints `/health`, `/agents`, `/chat`,
  `/complaint`, `/threads/{thread_id}`, `/cases`.
- `api/schemas.py`: Pydantic request/response validation (422 on bad
  input, 404 on unknown thread, structured `status: error` on graph
  failure, never a stack trace).
- `core/service.py`: shared service layer used by the API; runs the
  Supervisor graph with the MemorySaver checkpointer so clarification
  answers resume the same thread.
- `core/supervisor.py`: Supervisor routing decision, sub-agent
  registry with tool bindings, trace annotation for UI/API.
