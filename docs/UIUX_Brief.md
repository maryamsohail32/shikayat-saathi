# UI/UX Brief: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 2.0 (Outstanding UI/UX)

## 1. Design concept

Trustworthy, calm, civic. App gussa dilane ke liye nahi, madadgar saathi hai.
Sab se bara principle: **AI ka kaam dikhao**. LangGraph agents screen par
visible hain, sirf final letter nahi.

## 2. Design system

| Role | Color |
|---|---|
| Primary trust green | `#0F6B4F` |
| Accent amber | `#F2A33A` |
| Background | `#F7F8F5` |
| Surface cards | `#FFFFFF` |
| Text | `#1B2B27` |
| Success / warning / error | `#2E9E6B` / `#E0A100` / `#C8453B` |

- English/UI: Inter, headings Poppins.
- Urdu: Noto Nastaliq Urdu, RTL, line-height 2.2.
- Rounded cards, chips, badges, timeline, stepper, halki shadow.
- Streamlit chrome hidden, responsive category grid, visible focus outline.

## 3. Screens

### New Complaint

- Premium hero, journey strip, bijli/gas/telecom/banking/online-order category cards.
- Example buttons aur one-click Demo mode.
- Roman Urdu friendly microcopy, disclaimer aur privacy note.
- Keyboard-friendly form submit.

### Live Agent Pipeline

- LangGraph streaming updates se har agent ka completed step, result chip,
  decision aur latency dikhta hai.
- Clarification par paused human-in-the-loop state dikhta hai.
- Pending agents halke rang mein nazar atay hain.

### Result

- Category, company, severity aur level metric cards.
- Copy-ready Roman Urdu summary.
- Why-this-authority card: reason, official source, verified date.
- Completeness meter: deterministic field-count, AI confidence nahi.
- Severity explanation aur missing-information warning.
- Tabs: Complaint Letter, Escalation Plan, Facts, Agent Trace.

### Complaint Letter

- Polite/firm tone selector aur regenerate.
- English/Urdu letter toggle, Urdu RTL Nastaliq.
- Copy-ready code block, English/Urdu txt, complaint pack, printable HTML.
- WhatsApp share, follow-up date calculator aur ICS calendar reminders.

### Escalation Plan

- Escalation ladder/timeline, current level highlighted.
- Action plan with official links.
- Interactive evidence checklist, progress bar, missing-evidence warning.

### Facts

- Fact table with source tags: user ne bataya, system ne nikala,
  clarification se aya, user ne edit kiya.
- Editable facts form; save karne par letter aur plan regenerate hote hain.

### Agent Trace

- Agent journey flow, conditional-edge/loop highlight cards.
- Input, decision, output, edge aur latency table.

### My Cases

- Dashboard metrics, cases table, case status timeline, letter download,
  escalate action, status update aur escalation history.

### Evaluation

- Actual 30-case evaluation run, category/scope/level metrics, latency,
  expected-vs-predicted table, failures aur self-labeled limitation.

### How It Works

- Agent journey, generated Mermaid diagram, viva-ready sawal/jawab,
  disclaimer aur privacy note.

## 4. Microcopy

- Loading: "Aap ki shikayat samajh rahi hun..."
- Missing info: "Letter mazboot banane ke liye mujhe kuch maloomat chahiye"
- Empty cases: "Abhi koi case nahi. Pehli shikayat se shuru karein"
- Error tone: friendly, blame-free, Roman Urdu.

## 5. Accessibility and reliability

- Bara readable text, high contrast, labels har input par, focus outline.
- Urdu RTL sirf Urdu letter blocks par, poori page par nahi.
- Demo mode aur examples live demo reliability ke liye.
- Koi fake metric, fake confidence, placeholder ya unsupported claim nahi.
- Urdu PDF shaping scope mein nahi; Urdu screen/txt/printable HTML available hai.

## 6. Usability test plan

5 logon se 3 tasks karwayein: shikayat submit, letter copy, escalate.
Task completion, time aur problems honestly record karein. Chota sample ho
to limitation wazeh likhein; results invent na karein.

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


## v5 addendum: lively guide experience

The home page now opens with an animated gradient hero and a prominent
Saathi Guide panel with an inline SVG mascot, sparkle accents, chat
bubbles, quick-reply chips, free-text question form, and clear-chat action.
The sidebar contains a compact version of the same guide. Category and
journey elements have hover movement, empty states use friendly Roman Urdu
microcopy, and animations respect `prefers-reduced-motion`. The dark
projector palette and high-contrast text remain unchanged.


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
## v10 changes (11 Dec 2026): category card bugfix

Bug fix only, UI otherwise frozen. Category cards now use a 3+2 grid
with auto height (no fixed-height clipping), short labels (Bijli, Gas,
Telecom, Banking, Online order), bold 20px path lines fully visible,
and the example button inside each card border. The duplicate example
chips section below the cards was removed; cards fill the textbox.
The sidebar tagline was removed.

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

A compact cream/navy voice card sits directly above the complaint textbox so the flow stays straight: speak/upload, transcribe, review text, tone, magenta CTA. Heading is "Bol kar shikayat likhein" (language-aware, Nastaliq in Urdu mode), with large Record/Upload pill choices, large audio control, and a large primary transcribe button. Privacy copy states audio is sent only after record/upload plus button click and warns not to speak CNIC/OTP/PIN/full account numbers. Success copy tells the user to read/correct the transcript before running agents. The examples slider, projector sizes, and one-magenta-CTA hierarchy remain unchanged.

## v14 changes (11 Dec 2026): official source finder UI

A cream/navy source-finder card sits prominently on the result page before the tabs. Heading: "Complaint kahan aur kaisay bhejein?" (language-aware, Nastaliq in Urdu mode). Verified entries show a verified badge and source-checked date; unverified entries show a magenta unverified-guidance badge. The card shows authority, level, why, channel, four send steps, and a no-submission note. Large buttons provide official source, copy letter, WhatsApp share, email draft, and follow-up reminder; official-domain search links are separate secondary buttons. Projector sizes and the one-magenta-action hierarchy are retained.

## v15 changes (11 Dec 2026): typing/voice toggle

Approved preview implemented: heading "Complaint kaisay likhni hai?", two large pill buttons Likh kar / Bol kar, typing selected by default. This fixes the voice card pushing the typing box below the fold. Bol kar reveals mic/upload/transcribe; transcript returns to the typing box for edit, then tone and magenta CTA. Right examples slider unchanged; filling an example switches to Likh kar.
