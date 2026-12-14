# High-Level Design: Shikayat Saathi


![Shikayat Saathi High-Level Design diagram](diagrams/hld-agent-diagram.png)

*Class presentation HLD (agent-based, har agent ke bracket explanation ke sath): [hld-agent-diagram.html](diagrams/hld-agent-diagram.html). Animated version: [animated-hld-lld.html](diagrams/animated-hld-lld.html). Vector version: [hld-diagram.svg](diagrams/hld-diagram.svg).*

```mermaid
flowchart LR
    U[User: Likh kar / Bol kar] --> UI[Streamlit UI<br/>toggle + slider + review]
    UI --> G[LangGraph<br/>9 working agents]
    G -->|out of scope| R[Refer Out]
    G --> W[Whisper<br/>voice to text]
    G --> L[Groq LLM<br/>PII-masked polish / fallback]
    G --> KB[Authority KB<br/>verified sources]
    G --> DB[(SQLite<br/>cases + trace)]
    G --> O[Letter + Source Finder<br/>evidence + escalation]
```
Author: Maryam Sohail Ahmed | Version: 1.0 (MVP)

## 1. System context

```text
User (browser)
      |
      v
Streamlit UI (app.py)
      |
      v
LangGraph Workflow (core/graph.py + core/nodes.py)
      |            |                 |
      v            v                 v
Authority KB   Groq LLM (optional)  Report builder
(data/*.json)  letter polish only   (core/report.py)
      |
      v
SQLite (core/db.py): cases, drafts, traces, escalation events
```

## 2. Components

| Component | Responsibility |
|---|---|
| UI layer (`app.py`) | Input, clarification jawab, result tabs, My Cases, downloads |
| Graph layer (`core/graph.py`) | Nodes, conditional edges, loops, checkpointer |
| Agent nodes (`core/nodes.py`) | Har agent ka ek clear kaam |
| State (`core/state.py`) | Shared typed state, trace reducer |
| KB tool (`core/kb.py`) | Official authority entries load karna |
| LLM tool (`core/llm.py`) | Optional Groq polish, safe fallback |
| Persistence (`core/db.py`) | SQLite save/list/get/escalate/status |
| Report (`core/report.py`) | Markdown complaint pack |

## 3. Data flow

1. User text + tone UI se graph ko jata hai, naya thread_id banta hai.
2. Safety Router scope check karta hai. Out-of-scope par refer-out, END.
3. Intake facts nikalta hai, Triage category/company/severity deta hai.
4. Completeness Checker missing fields dekhta hai. Missing hon to
   Clarifier interrupt se graph pause hota hai; UI sawal dikhata hai;
   jawab `Command(resume=...)` se graph dobara chalta hai (max 2 rounds).
5. Authority Router level decide karke KB se official entry uthata hai.
6. Drafter letter likhta hai (template, ya key ho to LLM-polished).
7. Critic letter verify karta hai. Issues hon to Drafter dobara
   (max 2 revisions), warna Action Planner plan + checklist banata hai.
8. UI result dikhata hai. User chahe to case SQLite mein save hota hai,
   letter/pack download hota hai, baad mein escalate/status update hota hai.

## 4. Key design decisions

- **Rules pehle, LLM baad mein:** classification/routing deterministic
  hain taake bina key ke chale aur evaluation repeatable ho. LLM sirf
  letter ki language polish karta hai.
- **Company-first routing:** teeno regulators ka official process yahi
  hai, is liye level 1 hamesha company hai jab tak prior attempt aur
  unresolved reply na ho.
- **Trace har jagah:** har node apna decision state mein log karta hai;
  UI aur database dono mein nazar ata hai.
- **KB as data:** authority maloomat code mein hardcode nahi, JSON mein
  source aur verified date ke sath hain.

## 5. Scaling path (future)

SQLite -> Postgres, Streamlit -> FastAPI + frontend, KB admin review
process, WhatsApp interface, zyada categories. Graph design waisa hi
rahega, sirf checkpointer aur storage badlenge.

## 6. Presentation layer

```text
Streamlit UI
  |-- Live Agent Pipeline (LangGraph stream updates)
  |-- Result: letter / plan / editable facts / agent trace
  |-- Evaluation Dashboard (core/evaluation.py)
  |-- How It Works (agent journey + generated Mermaid)
  |
  +-- core/presentation.py: exports, completeness, regeneration
  +-- LangGraph workflow: safety, intake, triage, clarify, route, draft, critic, plan
  +-- SQLite: saved cases, drafts, traces, escalation events
```

Presentation layer workflow ko replace nahi karti; woh graph ke real updates, decisions aur edges ko visible banati hai.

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


## v5 addendum: guide component

Presentation layer now includes Saathi Guide beside the main complaint
workflow. The guide calls only `core/guide.py` deterministic answer
routing. It does not call the LangGraph graph, LLM wrapper, authority KB,
or database, so help interactions cannot change complaint state.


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

High-level flow adds an optional input adapter before the existing LangGraph workflow: microphone recording or audio upload -> explicit transcribe click -> Groq Whisper -> transcript in complaint textbox -> user review/edit -> existing 9-agent graph. Voice is not a graph node and does not change state schema, routing, authority KB, or submission behaviour. If transcription is unavailable, the typed path remains fully available.

## v14 changes (11 Dec 2026): official source finder

High-level flow adds a result-page guidance adapter after the existing LangGraph workflow: case result + verified authority KB -> source-finder panel -> official source/search links and user-controlled send actions. It is not a graph node and does not change state, routing, letter generation, or submission behaviour. Internet use is limited to links the user explicitly opens; there is no background web search or scraping.

## v15 changes (11 Dec 2026): typing/voice toggle

Input layer now has an explicit mode toggle before the LangGraph flow: typed text directly, or voice audio -> Whisper transcript -> same textbox review. Downstream agents, authority routing, source finder and storage are unchanged.

## v16 visual diagrams (11 Dec 2026)

Polished projector-readable HLD image and animated HTML were added under `docs/diagrams/`. The diagram reflects the current system: typing/voice toggle, examples slider, transcript review, 9 working LangGraph agents plus terminal `refer_out`, Whisper, PII-masked Groq letter polish with template fallback, verified authority KB, SQLite, Source Finder, evidence checklist and escalation ladder. It does not claim complaint submission.

## v17 changes (11 Dec 2026)

- Agent-based HLD diagram: 9 agents 3 steps mein, har agent ke neeche bracket explanation, taake class mein parh kar samjhaya ja sake. Cream/navy/magenta design.

## Final Capstone upgrade (14 Dec 2026): Supervisor architecture

![Capstone architecture](diagrams/capstone-architecture.png)

Supervisor Agent (`core/supervisor.py`) routes each complaint to four
specialized sub-agents with distinct tool bindings: Intake & Triage,
Authority & Source, Drafting & Critic, and Action Planning. The
Streamlit frontend connects to the FastAPI backend (`api/main.py`)
when `API_URL` is set; otherwise it runs in clearly labelled direct
mode. Conversation memory uses the LangGraph MemorySaver checkpointer
keyed by `thread_id`.
