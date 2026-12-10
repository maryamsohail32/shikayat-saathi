# Technical Requirement Document: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 1.0 (MVP)

## 1. Architecture summary

Streamlit UI -> LangGraph workflow (9 nodes, shared typed state) ->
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
