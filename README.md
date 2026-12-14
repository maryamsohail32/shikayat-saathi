# Shikayat Saathi

**Consumer Complaint Escalation Assistant** for Pakistan, built by
**Maryam Sohail Ahmed** as an individual final project for the
**Python for AI** course at Ashri Tech, NASTP (Sir Owais Rehmani).

User apni shikayat Roman Urdu ya English mein likhta hai. Ek LangGraph
multi-agent workflow usay samajhta hai, missing info poochta hai, formal
complaint letter likhta hai, letter ko critic agent se check karwata hai,
aur evidence checklist ke sath escalation plan deta hai: pehle company,
phir regulator.

## Final Capstone: Full-Stack Multi-Agent Application (Supervisor)

![Capstone architecture](docs/diagrams/capstone-architecture.png)

**Supervisor Agent** (`core/supervisor.py`) complaint parh kar route
decide karta hai aur decision trace shared state mein likhta hai.
Us ke neeche 4 specialized sub-agents hain, har ek ke apne worker
nodes aur tool bindings:

| Sub-agent | Worker nodes | Tools |
|---|---|---|
| Intake & Triage Agent | Safety, Intake, Triage, Completeness, Clarifier | fact extraction, category rules, clarifier interrupt |
| Authority & Source Agent | Authority Router | verified authority KB, official source finder |
| Drafting & Critic Agent | Drafter, Critic | template letter, Groq LLM polish, PII masking |
| Action Planning Agent | Action Planner | evidence checklist, follow-up reminders, escalation ladder |

- **State + memory:** shared typed state (`core/state.py`) aur LangGraph
  `MemorySaver` checkpointer. Har conversation ka `thread_id` hai;
  clarification ka jawab same thread par resume hota hai.
- **Error handling:** API structured errors deta hai (Pydantic 422
  validation, 404 unknown thread, graph failure par `status: error`),
  stack trace kabhi user ko nahi jata.
- **Backend:** FastAPI (`api/main.py`) with Pydantic models
  (`api/schemas.py`): `GET /health`, `GET /agents`, `POST /chat`,
  `POST /complaint`, `GET /threads/{thread_id}`, `GET /cases`.
- **Frontend:** Streamlit (`app.py`). `API_URL` set ho to frontend
  FastAPI backend se connected hota hai; warna direct mode, jo UI par
  wazeh labelled hai. Result page par Supervisor routing panel dikhta
  hai: kaun sa sub-agent chala, kaun sa tool use hua.

### Capstone run karna (backend + frontend)

```powershell
py -m pip install -r requirements.txt
# Terminal 1: backend
py -m uvicorn api.main:app --port 8000
# Terminal 2: frontend (backend se connected)
$env:API_URL="http://localhost:8000"
py -m streamlit run app.py --server.port 8502
```

API docs: http://localhost:8000/docs · App: http://localhost:8502

### Sample prompts

1. `K-Electric ne 2 mahine se ghalat bill bheja hai, 8500 rupay extra aye hain, pehle helpline par call ki thi lekin masla hal nahi hua`
2. `PTCL internet 3 din se band hai, pehle complaint ki thi jawab nahi aya`
3. `bijli ka bill ghalat aya hai` (Clarifier sawal poochega, jawab same thread par resume hoga)
4. `Meri salary account mein nahi ayi, bank ko pehle written complaint bhi ki thi`

## Scope (MVP)

- Categories: **electricity, gas, telecom/internet, banking, online shopping/courier**
- Input: Roman Urdu / English text
- Output: complaint letter, Roman Urdu summary, evidence checklist,
  action plan, escalation ladder, agent trace
- Cases SQLite mein save hote hain (My Cases page, escalate + status)

## LangGraph workflow

```text
START -> Safety Router --(out of scope)--> Refer Out -> END
              | in scope
              v
Intake -> Triage -> Completeness Checker
              ^              | missing info (max 2 rounds)
              |              v
              +--- Clarifier (interrupt: human-in-the-loop)
                             | complete
                             v
Authority Router -> Drafter -> Critic --(issues, max 2 revisions)--> Drafter
                                  | passed / limit reached
                                  v
                            Action Planner -> END
```

9 working agents: Safety Router, Intake, Triage, Completeness Checker,
Clarifier, Authority Router, Drafter, Critic, Action Planner, plus 1
terminal `refer_out` node for out-of-scope cases. Sab ek shared typed
state (`core/state.py`) par kaam karte hain. Conditional edges aur loop
limits code mein wazeh hain (`core/graph.py`).

## Run karna (Windows)

1. Repo ZIP download karke extract karein, ya GitHub Desktop se clone karein.
2. Folder mein Command Prompt kholein.
3. `py -m pip install -r requirements.txt`
4. (Optional, LLM polish ke liye) `.env.example` ko copy karke `.env`
   banayein aur apni Groq key likhein: `GROQ_API_KEY=...`
   Bina key ke bhi app chalta hai (template letter mode).
5. `py -m streamlit run app.py`

API key sirf `.env` mein rakhein. Kabhi GitHub par commit na karein
(`.gitignore` mein `.env` shamil hai).

## Tests aur evaluation

```bash
python -m unittest discover -s tests -v
python eval/run_eval.py
```

Evaluation set 30 self-labeled cases ka hai (author ne khud labels likhe),
is liye numbers sirf sanity check hain, benchmark nahi. Details
`docs/TRD.md` mein hain.

## Documents

- `docs/PRD.md`: Product Requirement Document
- `docs/TRD.md`: Technical Requirement Document
- `docs/UIUX_Brief.md`: UI/UX Brief
- `docs/Backend_Schema.md`: Backend Schema
- `docs/HLD.md`: High-Level Design
- `docs/LLD.md`: Low-Level Design
- `docs/Testing_Plan.md`: Testing Plan

## Authority data

`data/authorities.json` mein har category ke liye company-first aur
regulator-second entries hain. Har entry ke sath official `source_url`,
`verified_on` date aur verification status hai. Koi phone number, email,
deadline ya legal claim baghair official source ke nahi likha gaya.

## Disclaimer

Shikayat Saathi is a drafting and routing assistant. It is **not legal
advice** and it does **not submit complaints** for you. Bhejne se pehle
official website par channel aur details confirm karein.

## Outstanding UI/UX upgrade

- Live Agent Pipeline: LangGraph `stream_mode="updates"` se har agent ka step, result chip aur latency screen par dikhta hai.
- One-click Demo mode aur bijli/gas/telecom/banking/online-shopping example buttons.
- Agent Trace panel: input, decision, output, conditional edge/loop highlight aur latency.
- Why-this-authority card: reason, official source aur verified date.
- Deterministic completeness meter: tracked fields ka count, AI confidence nahi.
- Editable facts card with source tags; facts edit karke letter/plan regenerate hota hai.
- English + Urdu letter, copy-ready text, WhatsApp share, printable HTML report, complaint pack aur calendar `.ics` reminders.
- Interactive evidence checklist with progress aur missing-evidence warning.
- Polite/firm tone selector, severity explanation, follow-up date calculator.
- Evaluation dashboard: 30 self-labeled cases par actual run, failures aur limitations ke sath.
- How It Works page: agent journey, generated Mermaid diagram aur viva-ready sawal.
- Design system: deep green `#0F6B4F`, amber `#F2A33A`, off-white background, white cards, Inter/Poppins aur Noto Nastaliq Urdu RTL blocks.

## v3 upgrade: credibility, privacy aur hard evaluation

- **LLM mode vs fallback badge:** Home aur letter par wazeh badge hai.
  `GROQ_API_KEY` ho to Drafter letter ko LLM se polish karta hai
  (LLM mode: live); key na ho ya API fail ho to deterministic template
  letter rehta hai aur badge "Fallback template mode" kehta hai. Ye
  fallback kamzori nahi, reliability feature hai: API fail ho to bhi
  system crash nahi karta.
- **PII masking:** LLM ko bhejne se pehle CNIC, phone, card (Luhn-checked),
  IBAN aur email placeholders se badal jate hain; OTP/PIN/CVV hamesha ke
  liye hata diye jate hain (`core/privacy.py`). Mapping sirf memory mein
  rehti hai: database, logs ya checkpointer mein save nahi hoti. UI par
  masked count ka badge dikhta hai.
- **Hard evaluation:** `eval/hard_cases.jsonl` mein 40 mushkil cases hain
  (Roman Urdu spelling variants, Urdu script, mixed category, keyword
  traps, vague text, threat language). Ye bhi self-authored hain,
  independent benchmark nahi. Chalayein:
  `python -m eval.run_hard_eval --label template --save-last` aur
  `python -m eval.run_hard_eval --baseline --label kw`.
  LLM mode ke liye key ke sath `--llm --label llm`.
- **Dark-room UI:** projector-friendly dark palette, rendered LangGraph
  diagram (node kinds color-coded, conditional edges dashed), clickable
  category cards, clarification chat bubbles + quick replies, critic
  revision diff, letter paper preview.

### Hard evaluation results (11 Dec 2026, template mode)

| System | Scope accuracy | Category | Level | Failures |
|---|---|---|---|---|
| Shikayat Saathi graph (template) | 95.0% (P 1.00 / R 0.89) | 84.2% | 84.2% | 4 |
| Keyword baseline | 88% (P 0.89 / R 0.84) | 78.9% | 68.4% | 9 |

Failures (error analysis `eval/results/` CSV mein hai): H15 mixed
category (bijli+billing payment, banking expected, electricity predicted),
H20 threat language (safety router refer-out karta hai; label in-scope
tha, ye design decision hai), H31 bina keyword ke bijli case ("roshni ka
hisab"), H34 Urdu-script banking case jahan level detect nahi hua. 100% nahi hai, aur yahi honest
saboot hai ke cases asaan nahi thay. Template latency ~0.01s/case hai
kyunkay LLM call nahi hoti; LLM mode ki latency zyada hogi aur wo alag
se `--llm` run se measure karni hai.

Note: hard cases asal mein gas/ecommerce categories ke sath aye thay;
app ka scope sirf bijli/telecom/banking hai, is liye un cases mein
expected behaviour refer-out rakha gaya, aur pack ka level 3 (regulator)
app ke level 2 par map kiya gaya. Ye adaptation har case ke
`adaptation` field mein likhi hai.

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


## v5 changes: Saathi Guide aur lively UI

Home page aur sidebar mein **Saathi Guide** naam ka chhota guide chatbot
hai. Ye users ko Roman Urdu/English mein batata hai ke start kaise karein,
category kaise choose karein, kya info chahiye, 3 escalation levels kya
hain, privacy kaise kaam karti hai, LLM/fallback mode kya hai, letter
download/share kaise ho, reply na aye to kya karein, aur class demo ka
best order kya hai.

Guide deterministic rule-based hai (`core/guide.py`): API key ke baghair
chalta hai, quick-reply chips aur chat history session state mein rehti
hai, aur ye authority contacts ya legal claims invent nahi karta. Ye main
LangGraph complaint workflow se alag hai, is liye clarification, demo,
evaluation aur My Cases flow disturb nahi hota.

UI ko zyada lively banaya gaya hai: animated gradient hero, CSS/SVG
Saathi Guide mascot, playful microcopy, hover states, guide chat bubbles
aur delightful empty state. Dark projector contrast aur responsive layout
barqarar rakha gaya hai; reduced-motion preference par animations band ho
jati hain.


### Language toggle, typography aur wide layout

Sidebar mein **Roman Urdu / English / اردو** language toggle hai. Hero,
Saathi Guide, quick replies, sidebar navigation, examples, complaint form
aur page headings selected language mein switch hote hain; complaint letter
English/Urdu dono mein rehta hai. Kuch deep result/evaluation labels abhi
Roman Urdu/English mix mein hain, ye limitation honestly note ki gayi hai.

English typography Inter hai, display headings Bricolage Grotesque mein
hain. Urdu font **Noto Nastaliq Urdu 400/600/700** hai, wahi family aur
Google Fonts loading approach jo local Pakistan AQI app v11 mein use hua
tha. Urdu blocks RTL aur zyada line-height ke sath render hote hain.

Layout wide hai: content max-width `min(1720px, 97vw)`, sidebar
330-380px branded panel, responsive clamp typography/spacing, wrapping
buttons/cards, aur zoom par cut-off kam karne ke liye fixed heights avoid
ki gayi hain.

## v6 changes: spacious premium UI + natural Saathi Guide
- New palette: warm beige background, deep navy sidebar/text, vivid blue primary, magenta accent. Green is no longer dominant.
- Home simplified: hero, category choices, examples/demo, complaint form. Guide no longer occupies the home page.
- Saathi Guide opens from the sidebar/home button and answers natural free-text questions (run/install/API key/port/GitHub/category/privacy/escalation/demo), with PII-masked Groq help for unmatched questions when a key is present and a helpful deterministic fallback otherwise. It never says a question is "not in list".
- Fonts: Fraunces display, Inter body, Noto Nastaliq Urdu for Urdu.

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

Users who cannot type can now use **"Bol kar shikayat likhein"** above the complaint textbox. They can record with the microphone (`st.audio_input`) or upload wav/mp3/m4a/ogg/webm audio, then press the transcribe button. Groq Whisper (`whisper-large-v3` by default, optional `GROQ_WHISPER_MODEL`) transcribes the audio and fills the complaint textbox for review/editing; agents do not run automatically and no complaint is submitted. Roman Urdu/Urdu modes use the Urdu language hint, English mode uses English. Audio is sent only after the user records/uploads and clicks transcribe. Voice needs `GROQ_API_KEY` in `.env` and internet; without a key or on API failure the app shows a friendly message and typed complaints still work in fallback mode. Do not speak CNIC, OTP, PIN, CVV, or full account/card numbers. Sensitive details in the reviewed text are still masked before the LLM letter step.

## v14 changes (11 Dec 2026): official source finder

The result page now has a prominent language-aware **"Complaint kahan aur kaisay bhejein?"** panel. It uses the verified authority KB first and shows the authority, escalation level, why that authority was selected, the KB channel guidance, official `source_url`, and `verified_on` date. Buttons open the official source, reveal a copy-ready letter, share on WhatsApp, open a recipient-free email draft, and download follow-up calendar reminders. Curated official-domain search links help the user confirm the current channel on regulator/company sites. Unverified guidance, especially ecommerce seller/platform/courier steps, is clearly labelled and never presented as a verified contact. The app does not scrape random web results, invent contacts/deadlines, or claim that a complaint has been submitted; the user sends it through the official channel and saves the complaint/reference number.

## v15 changes (11 Dec 2026): typing/voice toggle

Home input now starts with the approved **"Complaint kaisay likhni hai?"** toggle: large **Likh kar / Bol kar** pill buttons. Typing is the default, so the complaint textbox, privacy line, tone pills, magenta CTA and Demo are visible in the straight flow without the voice card pushing typing below the fold. **Bol kar** opens mic recording + audio upload + transcribe; the transcript fills the same textbox and switches back to **Likh kar** for review/edit before tone/CTA. Filling an example from the right slider also switches to typing mode. Voice Whisper, official source finder, Nastaliq Urdu and projector design are unchanged.
