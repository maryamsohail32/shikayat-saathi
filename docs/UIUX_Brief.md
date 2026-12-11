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

- Premium hero, journey strip, bijli/telecom/banking category cards.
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
