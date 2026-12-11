# Product Requirement Document: Shikayat Saathi

Author: Maryam Sohail Ahmed | Course: Python for AI, Ashri Tech (NASTP)
Version: 1.0 (MVP)

## 1. Overview

Shikayat Saathi ek consumer complaint escalation assistant hai. User apni
shikayat Roman Urdu ya English mein likhta hai, system formal complaint
letter, evidence checklist aur step-by-step escalation plan bana deta hai.

## 2. Problem statement

Pakistan mein bijli, internet/telecom aur banking ki shikayatein aam hain,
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

In scope (MVP): electricity, telecom/internet, banking complaints.
Out of scope: gas, e-commerce/courier, criminal cases, harassment,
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

- MVP v1: 3 categories, text input, letter + plan + trace, SQLite cases.
- Future: gas/e-commerce categories, Urdu script letter, voice input,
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
