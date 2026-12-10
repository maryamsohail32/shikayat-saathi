# High-Level Design: Shikayat Saathi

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
