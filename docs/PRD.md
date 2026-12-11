# Product Requirement Document: Shikayat Saathi

Author: Maryam Sohail Ahmed | Course: Python for AI, Ashri Tech (NASTP)
Version: 1.0 (MVP)

## 1. Overview

Shikayat Saathi ek consumer complaint escalation assistant hai. User apni
shikayat Roman Urdu ya English mein likhta hai, system formal complaint
letter, evidence checklist aur step-by-step escalation plan bana deta hai.

## 2. Problem statement

Pakistan mein bijli, gas, internet/telecom, banking aur online shopping ki shikayatein aam hain,
lekin aksar logon ko ye nahi pata hota:

- shikayat pehle kis ko bhejni hai (company ya regulator),
- formal letter mein kya likhna hai,
- kaun se documents/evidence lagane hain,
- company jawab na de to agla step kya hai.

Natija: shikayat ya to hoti hi nahi, ya bina result ke reh jati hai.

## 3. Target users

- Aam consumers jinhein formal English letter likhna mushkil lagta hai.
- Students aur young professionals jo pehli baar complaint kar rahe hain.
- Elderly users ke bachay jo un ke liye letter tayyar karte hain.

## 4. Goals and non-goals

Goals:

- Roman Urdu/English input se ready-to-send complaint letter.
- Sahi escalation routing: company pehle, regulator baad mein.
- Missing information par sawal poochna, andaza na lagana.
- Har decision ka agent trace dikhana (transparency).

Non-goals:

- Legal advice dena.
- User ki taraf se complaint submit karna.
- Case jeetne ka wada karna.
- Criminal, harassment, property ya court matters handle karna.

## 5. Scope

In scope: electricity, gas, telecom/internet, banking, online shopping/courier complaints.
Out of scope: criminal cases, harassment,
property disputes, court filing. Out-of-scope input par Safety Router
refer-out message deta hai.

## 6. User stories

- "Main Roman Urdu mein likhun aur mujhe formal letter mil jaye."
- "Agar meri info adhoori hai to system mujh se pooch le."
- "Mujhe pata chale ke pehle company ko likhna hai ya regulator ko."
- "Mere cases save rahen taake main status aur escalation track kar sakun."

## 7. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Roman Urdu/English text input, tone choice (polite/firm) |
| FR-2 | Safety check: out-of-scope aur threat language par refer out |
| FR-3 | Facts extraction: amount, units, date/duration, reference number |
| FR-4 | Category, company aur severity classification |
| FR-5 | Missing info par clarifying question (human-in-the-loop, max 2 rounds) |
| FR-6 | Authority routing with official source link and verified date |
| FR-7 | Formal complaint letter generation |
| FR-8 | Critic check: invented facts, missing amount, threat language |
| FR-9 | Evidence checklist aur action plan |
| FR-10 | Case save (SQLite), My Cases list, status update, escalate action |
| FR-11 | Letter (.txt) aur poora complaint pack (.md) download |
| FR-12 | Agent trace view har run ke liye |
| FR-13 | Bina API key ke full workflow (template mode); key ho to LLM polish |

## 8. Non-functional requirements

- Response time: template mode mein seconds ke andar.
- Privacy: account number sirf masked (last 4 digits) rakha jata hai;
  API key sirf `.env` mein, kabhi UI ya logs mein nahi.
- Honesty: authority data sirf official sources se, verified date ke sath.
- Reliability: LLM fail ho to template letter par fallback, crash nahi.

## 9. User flow

1. User shikayat likhta hai, tone select karta hai.
2. Agents chalte hain. Info missing ho to sawal ata hai, user jawab deta hai.
3. Letter, plan, checklist aur trace nazar ate hain.
4. User letter download karke khud official channel par bhejta hai.
5. Case save karke baad mein status/escalation track karta hai.

## 10. Success metrics

- Category classification accuracy (labeled test set par).
- In-scope / out-of-scope detection accuracy.
- Escalation-level routing accuracy.
- Letter mein invented fact na ho (critic check).
- Demo task completion: input se letter tak bina error.

## 11. Assumptions and risks

- Authority channels badal sakte hain; KB ko waqt par re-verify karna hoga.
- Rules-based classification Roman Urdu ki har spelling nahi pakar sakta.
- LLM polish facts badal sakta hai; is liye critic check aur template
  fallback lazmi hain.

## 12. Release plan

- v4: 5 categories, 3 levels, text input, letter + plan + trace, SQLite cases.
- Future: blind evaluation, usability test, deployment,
  WhatsApp interface, Postgres + FastAPI backend.

## 13. Outstanding experience requirements

- AI ka kaam visible hona chahiye: live agent pipeline, result chips, latency aur trace.
- User ko authority selection ki wajah, official source aur verified date nazar ani chahiye.
- Completeness sirf deterministic field-count hogi; fake AI confidence nahi dikhaya jayega.
- Facts editable honge aur har fact ka source tag hoga.
- Letter English aur Urdu dono mein milega, copy/download/WhatsApp/print options ke sath.
- Evidence checklist interactive hogi aur missing evidence warning degi.
- Demo reliability ke liye one-click Demo mode aur category examples honge.
- Evaluation dashboard actual run ke numbers aur self-labeled limitation dono dikhayega.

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

### Personas (draft pack se, scope ke mutabiq)
| Persona | Needs |
|---|---|
| Ayesha, 24, working professional | Roman Urdu mein fast, correct letter; kya attach karna hai |
| Bilal, 20, student | Family bills, formal English mein kam confidence; simple guidance |
| Rubina, 58 (bachon ke zariye) | Urdu letter, bara text, kam steps |

### Requirement status (honest)
| Requirement | Status |
|---|---|
| 5 categories, 3 levels, clarification loop, critic loop | Done |
| PII masking before LLM, LLM/fallback badge | Done |
| Letter EN/UR, checklist, plan, WhatsApp, .ics, printable HTML | Done |
| My Cases save/escalate/status (SQLite) | Done |
| Evaluation dashboard + hard eval + baseline | Done |
| DOCX/PDF export | Planned (not implemented) |
| Blind evaluation cases by another person | Planned |
| Usability test results (5 participants, SUS) | Planned, no fake results |
| Deployment with secrets/rate limit | Planned |


## v5 addendum: Saathi Guide

New user story: as a first-time user, I can ask a small in-app guide
chatbot how to start, which category to choose, what information is
needed, how privacy works, and what to do if there is no reply. The guide
is deterministic, works without an API key, and does not provide legal
advice or invented authority contacts. Success is measured by whether a
new user can start a complaint without external help; no usability result
is claimed until tested with real participants.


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

Requirement added for users who cannot write/type a complaint: a prominent language-aware "Bol kar shikayat likhein" section sits directly above the complaint textbox in the main flow. The user records with the mic or uploads wav/mp3/m4a/ogg/webm audio, explicitly clicks transcribe, reviews/edits the transcript in the textbox, chooses tone, and only then runs the agents. Success criteria: no auto-submit, no fake transcript, clear no-key/API-failure message, typed flow unchanged. Limitation: voice transcription needs a Groq API key and internet; accents, noise, and place/company names can cause transcript errors, so human review is required.

## v14 changes (11 Dec 2026): official source finder requirement

Requirement: after the letter is prepared, the user must clearly see where and how to send the complaint. The result page shows a prominent language-aware source-finder panel with authority, level, routing reason, channel guidance, official source, verified date, send steps, copy/WhatsApp/email-draft/reminder actions, and curated official-domain search links. Success criteria: verified KB data is used first; unverified ecommerce guidance is labelled; no contact/deadline is invented; no submission claim is made. Limitation: search links require internet and user confirmation on the official site; the app does not live-scrape or auto-submit.

## v15 changes (11 Dec 2026): typing/voice toggle

Requirement: typing and voice must both be obvious on the first screen. The home flow now asks "Complaint kaisay likhni hai?" with large Likh kar / Bol kar pills, defaulting to Likh kar. Voice remains available one tap away; transcript review happens in the same textbox after switching back to typing. Example-slider fill also returns to typing mode. No auto-submit and no fake transcript.
